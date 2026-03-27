
#%% imports
#from re import sub
import sys
import os
import datetime
import traceback
import arcpy
import platform
import json
from arcpy.sa import *

# connect to netid
netid = os.getlogin()
if netid == 'bkgelder':
    sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Data_Sharing\\Scripts\\basics'))
else:
    sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Scripts\\basics'))

import dem_functions2 as df

#checkout extensions and set environment variables
arcpy.CheckOutExtension("spatial")
arcpy.env.overwriteOutput = True

start_time=datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')
# sys.stdout = open(f"D:\\DEP_tim_random_flowpath_update_testing\\run_logs\\run_log_{start_time}.txt", "w")


arcpy.env.overwriteOutput = True
arcpy.env.compression = "NONE"
arcpy.CheckOutExtension("spatial")
arcpy.CheckOutExtension("ImageAnalyst")

#check if the terminal is an interacive jupyter one and only save the first value of sys.argv if it is
#so the script can be run interactively in VScode
run_info=sys.argv

for each in sys.argv:
    if "jupyter" in each:
        run_info=[sys.argv[0]]

class Logger(object):
    def __init__(self):
        self.terminal = sys.stdout
        self.log = open(f"D:\\DEP_tim_random_flowpath_update_testing\\run_logs\\run_log_{start_time}.txt", "a")
   
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)  

    def flush(self):
        # this flush method is needed for python 3 compatibility.
        # this handles the flush command by doing nothing.
        # you might want to specify some extra behavior here.
        pass    

sys.stdout = Logger()

print(f"Script started at: {start_time}")

#%%
# ***FUNCTIONS***

# Generic function to check the projection on a raster or featureclass against one provide, project into the desired one 
# if needed and then return the correct location no mater which case is true
 
def projection_fixer(input_raster_or_fc, input_WKID_string, processing_geodatabase):
    
    base_name=os.path.basename(arcpy.Describe(input_raster_or_fc).catalogPath)
    output_name=base_name+f"_{input_WKID_string}_reprojection"
    output_path=os.path.join(processing_geodatabase,output_name)
    projection_method=arcpy.Describe(input_raster_or_fc).spatialReference
    current_WKID_string=str(projection_method.factoryCode)
    
    #check if a reprojection of the fc/raster has already been created in the given geodatabase
    if not arcpy.Exists(output_path):

        #if a reprojection hasn't been done, check if the current projection is the one you want, otherwise reproject it
        if current_WKID_string == input_WKID_string:
            return_location=input_raster_or_fc
            print(f"{input_raster_or_fc} already in WKID: {input_WKID_string}")
                
        else:
            return_location=output_path
            if arcpy.Describe(input_raster_or_fc).dataType == "FeatureClass":
                arcpy.Project_management(input_raster_or_fc, output_path, input_WKID_string)  
            elif arcpy.Describe(input_raster_or_fc).dataType == "RasterDataset":
                arcpy.management.ProjectRaster(input_raster_or_fc,output_path,input_WKID_string)    
        
    else:
        print(f"{output_path} already exists")
        return_location=output_path

        

    return(return_location)


# Preprocessing functions are run on HUC12 scale data 

# Flow preprocessing uses unfilled, hole-punched DEMs
def preprocessing_flow_rasters(input_DEM,grid_order_threshold):
    with arcpy.EnvManager(cellSize=input_DEM, snapRaster=input_DEM):
        HUC_12_flow_direction = arcpy.sa.FlowDirection(in_surface_raster=input_DEM, force_flow="NORMAL",out_drop_raster='', flow_direction_type="D8")
        HUC_12_flow_accumulation=arcpy.sa.FlowAccumulation(in_flow_direction_raster=HUC_12_flow_direction, in_weight_raster="", data_type="FLOAT", flow_direction_type="D8")
        HUC_12_grid_order=arcpy.sa.StreamOrder(HUC_12_flow_accumulation,HUC_12_flow_direction)
    
        #Here I make the raster for areas of higher grid order than the provided threshold so later I can use an con statement and isnull to flip it.
        #I did it this way because flow initiation cells (0 flow accumulation) are considered null by the stream order tool and so later for flowpath 
        # limiting the initiation cells were getting dropped out
        HUC_12_above_grid_order_threshold=arcpy.sa.Con(in_conditional_raster=HUC_12_grid_order, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause=f"VALUE > {grid_order_threshold}")
    
    return(HUC_12_flow_direction, HUC_12_flow_accumulation, HUC_12_grid_order, HUC_12_above_grid_order_threshold)


# used in forest mode to clip out the current HUC 12 from the whole landfire raster 
# and return a raster with a spatial reference matching the DEM provided

def preprocessing_cut_landfire_to_HUC(canopy_cover_raster, HUC_12_DEM, HUC_12_boundary, processing_geodatabase):
    #wkid:26915 = UTM zone 15  wkid:5070 = Albers

    HUC_12_string=os.path.basename(HUC_12_DEM).replace(".tif","").replace("ep3m","")
    canopy_sr=arcpy.Describe(canopy_cover_raster).spatialReference
    HUC_12_DEM_sr=arcpy.Describe(HUC_12_DEM).spatialReference
    canopy_sr_string=str(canopy_sr.factoryCode)
    HUC_12_DEM_sr_string=str(HUC_12_DEM_sr.factoryCode)
    converted_boundary_path=os.path.join(processing_geodatabase,os.path.basename(HUC_12_boundary))+"_"+canopy_sr_string
    converted_boundary=arcpy.management.Project(HUC_12_boundary,converted_boundary_path,canopy_sr)
    clipped_canopy_cover_raster_path=os.path.join(processing_geodatabase,"canopy_cover_"+HUC_12_string)+"_"+canopy_sr_string
    clipped_canopy_cover_raster=arcpy.management.Clip(in_raster=canopy_cover_raster, out_raster=clipped_canopy_cover_raster_path, in_template_dataset=converted_boundary,clipping_geometry="NONE")
    reprojected_clipped_canopy_cover_raster_path=os.path.join(processing_geodatabase,"canopy_cover_"+HUC_12_string)+"_"+HUC_12_DEM_sr_string
    with arcpy.EnvManager(cellSize=HUC_12_DEM, snapRaster=HUC_12_DEM): 
        reprojected_clipped_canopy_cover_raster=arcpy.management.ProjectRaster(clipped_canopy_cover_raster,reprojected_clipped_canopy_cover_raster_path,HUC_12_DEM_sr)
        #arcpy.ia.Reproject(clipped_Albers_canopy_cover_raster, {"wkid" : 26915})
        #arcpy.management.Shift(clipped_UTM_15_canopy_cover_raster, "HUC12_UTM_15_canopy_cover_raster","0","0",input_DEM)

    return(reprojected_clipped_canopy_cover_raster)

def preprocessing_make_flow_endpoints(field_boundaries_feature, channels_feature, flow_accumulation_raster, flow_endpoints_raster_name, thresholded_grid_order, processing_geodatabase):
    
    #set up names, environment variables and rasters for possible flow end point inputs
    HUC_12_channel_raster="channels"
    HUC_12_field_boundaries_raster="fld_bndries"
    
    with arcpy.EnvManager(cellSize=flow_accumulation_raster, snapRaster=flow_accumulation_raster):
        projection_method=arcpy.Describe(flow_accumulation_raster).spatialReference
        
        arcpy.conversion.FeatureToRaster(channels_feature, 'LINKNO', HUC_12_channel_raster)
        arcpy.conversion.FeatureToRaster(field_boundaries_feature, 'isAG', HUC_12_field_boundaries_raster)
        
        #combine all the possible enpoints: Null flow accumulation (flow spots that have weird issues where they form a circle), 
        # null land use (land that isn't coded as either ag nor non-ag), 
        # grid order threshold (land that is above the input threshold for distiguishing between sheet and rill and gulley erosion),
        # channel cells,
        # and cells coded as non-ag land

        null_flow_accumulation=arcpy.sa.Con(IsNull(flow_accumulation_raster), 1)
        null_land_use=arcpy.sa.Con(IsNull(HUC_12_field_boundaries_raster), 1)
        HUC_12_ag_land_raster=arcpy.sa.Con(in_conditional_raster=HUC_12_field_boundaries_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE >= 1")
        HUC_12_non_ag_land_raster=arcpy.sa.Con(in_conditional_raster=HUC_12_field_boundaries_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
        arcpy.management.CreateMosaicDataset(processing_geodatabase, flow_endpoints_raster_name, projection_method)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_channel_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_non_ag_land_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=null_flow_accumulation)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=null_land_use)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=thresholded_grid_order)

    return(flow_endpoints_raster_name, HUC_12_ag_land_raster, HUC_12_non_ag_land_raster)


def preprocessing_make_forest_flow_endpoints(HUC_12_canopy_cover_raster, HUC_12_boundary, channels_feature, OSM_roads_feature,OSM_railroads_feature,
                                             OSM_waterways_feature, OSM_water_feature, USFS_roads_feature, USFS_trails_feature,
                                             state_forest_roads_feature, flow_accumulation_raster, forest_flow_endpoints_raster_name, forest_flow_endpoints_buffered_raster_name,
                                             thresholded_grid_order, processing_geodatabase):
    
    #set up names, environment variables and rasters for possible flow end point inputs
    HUC_12_channel_raster="channels"

    # HUC_12_roads_OSM="roads_OSM"
    # HUC_12_railroads_OSM="railroads_OSM"
    # HUC_12_waterways_OSM="waterways_OSM"
    # HUC_12_water_OSM="water_OSM"

    # HUC_12_trails_USFS="trails_USFS"
    # HUC_12_roads_USFS="roads_USFS"
    # HUC_12_roads_state="roads_state"
    
    files_to_clip=[OSM_roads_feature,OSM_railroads_feature,OSM_waterways_feature, OSM_water_feature, USFS_roads_feature, USFS_trails_feature,state_forest_roads_feature]

    with arcpy.EnvManager(scratchWorkspace=processing_geodatabase, workspace=processing_geodatabase,cellSize=flow_accumulation_raster, snapRaster=flow_accumulation_raster):
        
        projection_method=arcpy.Describe(flow_accumulation_raster).spatialReference

        # make and combine all the possible enpoints: 
        # roads (OSM, Forest service, state forest)
        # railways (OSM)
        # waterways (OSM)
        # water (OSM)
        # 
        # channel cells,
        # non-forested land,
        # Null flow accumulation (flow spots that have weird issues where they form a circle),  
        # grid order threshold (land that is above the input threshold for distiguishing between sheet and rill and gulley erosion),


        arcpy.conversion.FeatureToRaster(channels_feature, 'LINKNO', HUC_12_channel_raster)
        
        null_flow_accumulation=arcpy.sa.Con(IsNull(flow_accumulation_raster), 1)
        HUC_12_non_forest_land_raster=SetNull(HUC_12_canopy_cover_raster,1,"CC_PERCENT <> 'Non-Forested'")
        HUC_12_forest_land_raster=SetNull(HUC_12_canopy_cover_raster,1,"CC_PERCENT = 'Non-Forested'")
        
        arcpy.management.CreateMosaicDataset(processing_geodatabase, forest_flow_endpoints_raster_name, projection_method)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_channel_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_non_forest_land_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=null_flow_accumulation)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=thresholded_grid_order)
        
        arcpy.management.CreateMosaicDataset(processing_geodatabase, forest_flow_endpoints_buffered_raster_name, projection_method)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_buffered_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_channel_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_buffered_raster_name, raster_type= "Raster Dataset", input_path=HUC_12_non_forest_land_raster)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_buffered_raster_name, raster_type= "Raster Dataset", input_path=null_flow_accumulation)
        arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_buffered_raster_name, raster_type= "Raster Dataset", input_path=thresholded_grid_order)
        
        for each_file in files_to_clip:
            
            fc_save_name=os.path.join(processing_geodatabase,os.path.basename(each_file)+"_clipped")
            fc_buffer_name=fc_save_name+"_buffered"
            raster_save_name=os.path.join(processing_geodatabase,os.path.basename(each_file)+"_raster")
            raster_buffer_save_name=raster_save_name+"_buffered"
            arcpy.analysis.Clip(each_file,HUC_12_boundary,fc_save_name)
            arcpy.analysis.Buffer(in_features=fc_save_name, out_feature_class=fc_buffer_name, buffer_distance_or_field="9 meters")
            if int(arcpy.management.GetCount(fc_save_name)[0]) > 0:
                arcpy.conversion.FeatureToRaster(fc_save_name, "OBJECTID" , raster_save_name)
                arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_raster_name, raster_type= "Raster Dataset", input_path=raster_save_name)
                arcpy.conversion.FeatureToRaster(fc_buffer_name, "OBJECTID" , raster_buffer_save_name)
                arcpy.management.AddRastersToMosaicDataset(in_mosaic_dataset=forest_flow_endpoints_buffered_raster_name, raster_type= "Raster Dataset", input_path=raster_buffer_save_name)
                
            else:
                print(f"{each_file} has no intersection with {HUC_12_boundary}")

    return(forest_flow_endpoints_raster_name,forest_flow_endpoints_buffered_raster_name, HUC_12_forest_land_raster,HUC_12_non_forest_land_raster)
    

def create_subcatchment_selection_list(subcatchments_feature, land_cover_raster, channels_feature, processing_geodatabase,
                                       minimum_subcatchment_size="60702.9", sorting_type="TOTAL", subcatchments_upper_limit=None,
                                       min_land_cover_fraction=None):
    with arcpy.EnvManager(workspace=processing_geodatabase,scratchWorkspace=processing_geodatabase):
        try:
        
            # calculate land cover (for DEP, forest or agriculture) area in each subcatchment by watershed number
            subcatchment_land_cover_area = TabulateArea(subcatchments_feature, "WSNO", land_cover_raster, "Value", "land_cover_area")
                        
            # create and join features for processing. subcatchment feature is needed for calculating ag land percent and channel feature for slope
            subcatchment_layer = arcpy.MakeFeatureLayer_management(subcatchments_feature, "subcatchment_lyr")
            channel_layer = arcpy.MakeFeatureLayer_management(channels_feature, "channel_lyr")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", subcatchment_land_cover_area, "WSNO")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", channel_layer, "WSNO")

            
            # selector sting names
            subcatchment_area = os.path.basename(subcatchments_feature) + ".Shape_Area"
            subcatchment_slope = os.path.basename(channels_feature) + ".Slope"
            subcatchment_watershed_number = os.path.basename(subcatchments_feature) + ".WSNO"

            # create selctor string to set limits on subcatchments area (default is at least 15 acres) and slope

            selector_string = f"{subcatchment_area} >= {minimum_subcatchment_size} AND {subcatchment_slope} > 0"

            #create empty lists and populate it with subcatchments that fit the criteria in the selector string
            subcatchment_sorting = []
            selected_subcatchments = []

            with arcpy.da.SearchCursor(subcatchment_layer, ["land_cover_area.VALUE_1", subcatchment_watershed_number, subcatchment_area], selector_string) as scur:
                for srow in scur:
                    subcatchment_sorting.append(srow)
 
            subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0] is not None]


            if sorting_type.upper() == "TOTAL":
                print("Subcatchments sorted by total land cover area before thresholding")
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                # print(subcatchment_sorting)
 
            elif sorting_type.upper() == "PERCENT":
                print("Subcatchments sorted by percent land cover area before thresholding")
                subcatchment_sorting=[[subcatchment[0]/subcatchment[2], subcatchment[1]] for subcatchment in subcatchment_sorting]    
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                # print(subcatchment_sorting)
                
                if min_land_cover_fraction is not None:
                    print(f"Subcatchments with less than {min_land_cover_fraction*100}% land cover are ignored")
                    subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0]>=min_land_cover_fraction]
                           
            else:
                print("Subcatchment sorting method not properly defined")
                


            if subcatchments_upper_limit is not None and len(subcatchment_sorting) > int(subcatchments_upper_limit):
                print(f"Total number of subcatchments selected limited to {subcatchments_upper_limit}")
                subcatchment_sorting=subcatchment_sorting[:int(subcatchments_upper_limit)]

            for subcatchment in subcatchment_sorting:
                selected_subcatchments.append(subcatchment[1])
            
            print(f"Total number of subcatchments selected is {len(selected_subcatchments)}")
            print(f"Subcatchment selection list is : {selected_subcatchments}")

        except:
            print("Something went wrong with subcatchment selection")

    return(selected_subcatchments)


# def create_subcatchment_selection_list(subcatchments_feature, ag_land_raster, channels_feature, processing_geodatabase,sorting_type="TOTAL", subcatchments_upper_limit=100, min_percent_ag_land_threshold=None):
    with arcpy.EnvManager(workspace=processing_geodatabase,scratchWorkspace=processing_geodatabase):
        try:
        
            # calculate ag area in each subcatchment by watershed number
            subcatchment_ag_area = TabulateArea(subcatchments_feature, "WSNO", ag_land_raster, "Value", "ag_land_area")

            # create and join features for processing. subcatchment feature is needed for calculating ag land percent and channel feature for slope
            subcatchment_layer = arcpy.MakeFeatureLayer_management(subcatchments_feature, "subcatchment_lyr")
            channel_layer = arcpy.MakeFeatureLayer_management(channels_feature, "channel_lyr")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", subcatchment_ag_area, "WSNO")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", channel_layer, "WSNO")

            
            # selector sting names
            subcatchment_area = os.path.basename(subcatchments_feature) + ".Shape_Area"
            subcatchment_slope = os.path.basename(channels_feature) + ".Slope"
            subcatchment_watershed_number = os.path.basename(subcatchments_feature) + ".WSNO"

            # create selctor string to set limits on subcatchments

            selector_string = f"{subcatchment_area} >= 60702.9 AND {subcatchment_slope} > 0"
        
            #create empty lists and populate it with subcatchments that fit the criteria in the selector string
            subcatchment_sorting = []
            selected_subcatchments = []

            with arcpy.da.SearchCursor(subcatchment_layer, ["ag_land_area.VALUE_1", subcatchment_watershed_number, subcatchment_area], selector_string) as scur:
                for srow in scur:
                    subcatchment_sorting.append(srow)

            #get rid of subcatchments with no value for ag_land_area.VALUE_1
            subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0] is not None]

            
            if sorting_type.upper() == "TOTAL":
                print("Subcatchments sorted by total ag land before thresholding")
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                print(subcatchment_sorting)

                if len(subcatchment_sorting) > int(subcatchments_upper_limit):
                    subcatchment_sorting=subcatchment_sorting[:subcatchments_upper_limit]


            elif sorting_type.upper() == "PERCENT":
                print("Subcatchments sorted by percent ag land before thresholding")
                subcatchment_sorting=[[subcatchment[0]/subcatchment[2], subcatchment[1]] for subcatchment in subcatchment_sorting]    
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                print(subcatchment_sorting)
                
                if min_percent_ag_land_threshold is not None:
                    print("Subcatchments selected based on percent ag land value being over threshold")
                    subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0]>=min_percent_ag_land_threshold]

                            
                elif len(subcatchment_sorting)> int(subcatchments_upper_limit):
                    print("Subcatchments selected based on total number")
                    subcatchment_sorting=subcatchment_sorting[:subcatchments_upper_limit]
                    

            else:
                print("threshold type not properly defined")

            for subcatchment in subcatchment_sorting:
                selected_subcatchments.append(subcatchment[1])
            
            
        except:
            print("something went wrong with subcatchment selection")

    return(selected_subcatchments)


# def create_forest_subcatchment_selection_list(subcatchments_feature, forest_land_raster, channels_feature, processing_geodatabase, sorting_type="TOTAL", subcatchments_upper_limit=None, min_percent_forest_land_threshold=None):
    with arcpy.EnvManager(workspace=processing_geodatabase,scratchWorkspace=processing_geodatabase):
        try:
        
            # calculate forest area in each subcatchment by watershed number
            subcatchment_forest_area = TabulateArea(subcatchments_feature, "WSNO", forest_land_raster, "Value", "forest_land_area")
            
            
            # create and join features for processing. subcatchment feature is needed for calculating ag land percent and channel feature for slope
            subcatchment_layer = arcpy.MakeFeatureLayer_management(subcatchments_feature, "subcatchment_lyr")
            channel_layer = arcpy.MakeFeatureLayer_management(channels_feature, "channel_lyr")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", subcatchment_forest_area, "WSNO")
            arcpy.AddJoin_management(subcatchment_layer, "WSNO", channel_layer, "WSNO")

            
            # selector sting names
            subcatchment_area = os.path.basename(subcatchments_feature) + ".Shape_Area"
            subcatchment_slope = os.path.basename(channels_feature) + ".Slope"
            subcatchment_watershed_number = os.path.basename(subcatchments_feature) + ".WSNO"

            # create selctor string to set limits on subcatchments

            selector_string = f"{subcatchment_area} >= 60702.9 AND {subcatchment_slope} > 0"

            #create empty lists and populate it with subcatchments that fit the criteria in the selector string
            subcatchment_sorting = []
            selected_subcatchments = []

            with arcpy.da.SearchCursor(subcatchment_layer, ["forest_land_area.VALUE_1", subcatchment_watershed_number, subcatchment_area], selector_string) as scur:
                for srow in scur:
                    subcatchment_sorting.append(srow)

            
            subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0] is not None]

            
            if sorting_type.upper() == "TOTAL":
                print("Subcatchments sorted by total forest land before thresholding")
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                print(subcatchment_sorting)

                

            elif sorting_type.upper() == "PERCENT":
                print("Subcatchments sorted by percent forest land before thresholding")
                subcatchment_sorting=[[subcatchment[0]/subcatchment[2], subcatchment[1]] for subcatchment in subcatchment_sorting]    
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                print(subcatchment_sorting)
                
                if min_percent_forest_land_threshold is not None:
                    print("Subcatchments selected based on percent forest land value being over threshold")
                    subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0]>=min_percent_forest_land_threshold]
               
            
            else:
                print("threshold type not properly defined")

            if subcatchments_upper_limit is not None and len(subcatchment_sorting) > int(subcatchments_upper_limit):
                print(f"Total number of subcatchments selected limited to {subcatchments_upper_limit}")
                subcatchment_sorting=subcatchment_sorting[:int(subcatchments_upper_limit)]


            for subcatchment in subcatchment_sorting:
                selected_subcatchments.append(subcatchment[1])
            
            
        except:
            print("something went wrong with subcatchment selection")

    return(selected_subcatchments)




#%%

#******VARIABLE DECLARATIONS FOR RUNS FROM THE TERMINAL AND COMMAND LINE*****
                        
#2/9/24
#If run from the command line, a json file can be supplied with dictionaries for the processing projection/huc12 list, the run parameters
#and/or the optional_parameters.  If no json is provided the hard-coded defaults are used. Each dictionary can be included in the json
#dictionary file or not, but each must be complete not to throw an error. When run from the terminal, script uses the hard-coded defaults

"""optional_parameters contains some option tweaks the grid order threshold up to which the area is included, 
the percent ag land threshold below which a subcatchment is excluded,
a number for the seed of the random generator to get repeatable results between runs,
what sorting method for land area in the subcatchments TOTAL or PERCENT,
how random flowpaths to select in each subcatchment and
the number of iterations the random selector portion attempts in a subcatchment before aborting and moving to the next one
"""

#default values for the run dictionaries
    
##First are nested dictionaries used to bulk process. 
##structure is dict = {"processing method" (forest or agriculture):{"wkid number" (indicates the projeciton type):[list of huc12 numbers]}}

# processing_projection_dict={"forest":{"26915":["090300010705","090300010707","090300010708"]}}#,"26914":["090300010705","090300010707","090300010708"]}}
# processing_projection_dict={"forest":{"26915":["090300010701","090300010702","090300010703","090300010704","090300010706","090300010709"]}}

processing_projection_dict={"forest":{"26915":["090300010703"]}}
    
run_parameters_dict={"ACPFyear": "2022",
                    "interpType" : "mean18",
                    "cellSize" : "3"}

optional_parameters_dict={"grid_order_threshold_value":4,
                        "minimum_landcover_percent":0.25,
                        "random_generator_seed":1985,
                        "land_area_sorting_method":"PERCENT",
                        "number_of_flowpaths":1,
                        "random_iterations_limit":20,
                        "versioning_string":'tim_random_flowpath_update_testing',
                        "total_subcatchments_cutoff":100,
                        "minimum_subcatchment_area_sq_m": "60702.9",
                        "forest_roads_gdb_path":"C:\\Users\\idep2\\Desktop\\tim_stuff\\forest_roads_26915.gdb"}

#string to add to the save directory for versioning and overwrite protection



print(f"run_info is {run_info}")

#optional_parameters= [4,0.25,1985,"TOTAL"]
if len(run_info) == 1:
    print("running from terminal")
    
elif len(run_info) == 2:
    print("running from the command line")
    print(str(run_info[1]))
    try:
        print(run_info[1])
        run_json_dict=json.load(open(run_info[1]))
        print("json load worked")
        # jsnd=json.dumps(run_json_dict)
        # print(jsnd)
        if "run_list" in run_json_dict:
            processing_projection_dict=run_json_dict["run_list"]
            print(f"WKID and HUC12 run dictionary provided by json run file: \n{processing_projection_dict}")
        else:
            print(f"WKID and HUC12 run dictionary not in json run file, using defaults: \n{processing_projection_dict}")
        
        if "run_parameters" in run_json_dict:
            run_parameters_dict=run_json_dict["run_parameters"]
            print(f"Run paramters dictionary provided by json run file: \n{run_parameters_dict}")
        else:
            print(f"Run paramters dictionary not in json run file, using defaults: \n{run_parameters_dict}")
            
        if "optional_run_paramters" in run_json_dict:
            optional_parameters_dict=run_json_dict["optional_run_parameters"]
            print(f"Optional paramters dictionary provided by json run file: \n{optional_parameters_dict}")
        else:
            print(f"Optional paramters dictionary not in json run file, using defaults: \n{optional_parameters_dict}")


    except:
        print("Something went wrong with the json or your file path is invalid")

elif len(run_info) == 4:
    print("Running from another python script")
    processing_projection_dict={run_info[1]:{run_info[2]:[run_info[3]]}}

else:
    print("Wrong number of sys.arv values")


grid_order_threshold_value=optional_parameters_dict["grid_order_threshold_value"]
minimum_landcover_percent=optional_parameters_dict["minimum_landcover_percent"]
random_generator_seed_number=optional_parameters_dict["random_generator_seed"]
land_area_sorting_method=optional_parameters_dict["land_area_sorting_method"]
flowpaths_per_subcatchment=optional_parameters_dict["number_of_flowpaths"]
random_raster_iteration_limit=optional_parameters_dict["random_iterations_limit"]
versioning_string=optional_parameters_dict["versioning_string"]
subcatchtments_count_cutoff=optional_parameters_dict["total_subcatchments_cutoff"]
minimum_subcatchment_area=optional_parameters_dict["minimum_subcatchment_area_sq_m"]
forest_roads_gdb=optional_parameters_dict["forest_roads_gdb_path"]

for terrain_type, WKID_HUC_dict in processing_projection_dict.items():
    for current_WKID, current_HUC_12s_list in WKID_HUC_dict.items():
        for current_HUC_12 in current_HUC_12s_list:        
            try:
                node = platform.node()
                ACPFyear = run_parameters_dict["ACPFyear"]
                huc12 = current_HUC_12
                srOutCode = current_WKID
                interpType = run_parameters_dict["interpType"]
                cellSize = int(run_parameters_dict["cellSize"])

                nowYmd = datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')
                
                location_dictionary = df.loadVariablesDict(node, ACPFyear, huc12, srOutCode, interpType, cellSize, nowYmd)
                location_dictionary_versioned = df.loadVariablesDict(node, ACPFyear, huc12, srOutCode, interpType, cellSize, nowYmd, versioning_string)

                #%%
                
                #check if a processing directory and geodatabase exist and if they don't, make them
                
                processing_directory_path=os.path.join(location_dictionary_versioned['acpfStart']+"_"+versioning_string,os.path.join(terrain_type.lower(),os.path.join(current_HUC_12[:8],current_HUC_12)))
                print(f"Processing in {processing_directory_path}")

                processing_gdb=os.path.join(processing_directory_path,"processing.gdb")

                if not os.path.exists(processing_directory_path):
                    os.makedirs(processing_directory_path)
                    arcpy.management.CreateFileGDB(processing_directory_path, "processing.gdb")

                elif not os.path.exists(processing_gdb):
                    arcpy.management.CreateFileGDB(processing_directory_path, "processing.gdb")

                #set workspace and scratch to processing geodatabase
                arcpy.env.workspace=processing_gdb
                arcpy.env.scratchWorkspace=processing_gdb


                #set up input names while also checking they are in the correct projection
                punched_dem_path=projection_fixer(location_dictionary["pElevFile"],current_WKID,processing_gdb)
                subcatchment_boundaries_path=projection_fixer(location_dictionary["pdCatch"],current_WKID,processing_gdb)
                channel_path=projection_fixer(location_dictionary["pdChnl"],current_WKID,processing_gdb)
                flowpaths_path=location_dictionary_versioned["FPath_Mosaic_out"]
                flowpath_lengths_path=location_dictionary_versioned["FPLen_Mosaic_out"]
                grid_order_path=location_dictionary_versioned["GordRaster"].replace("M","D",1)
                                
                if terrain_type.upper()=="AGRICULTURE":
                    field_boundaries_path=projection_fixer(location_dictionary["fieldBoundaries"],current_WKID,processing_gdb)    

                elif terrain_type.upper()=="FOREST":
                    OSM_roads=projection_fixer(location_dictionary["roadsfc"],current_WKID,processing_gdb)
                    OSM_railroads=projection_fixer(location_dictionary["rrsfc"],current_WKID,processing_gdb)
                    OSM_waterways=projection_fixer(location_dictionary["waterwaysfc"],current_WKID,processing_gdb)
                    OSM_water=projection_fixer(location_dictionary["waterfc"],current_WKID,processing_gdb)

                    USFS_roads=projection_fixer(os.path.join(forest_roads_gdb,"us_fs_roads"),current_WKID,processing_gdb)
                    USFS_trails=projection_fixer(os.path.join(forest_roads_gdb,"us_fs_trails"),current_WKID,processing_gdb)

                    state_FS_roads=projection_fixer(os.path.join(forest_roads_gdb, "mn_dnr_roads"),current_WKID,processing_gdb)
                    landfire_canopy_raster=location_dictionary["canopyCoverMap"]
                    buffered_HUC_12_boundary=projection_fixer(location_dictionary["bufferedBoundaries"],current_WKID,processing_gdb)

                    # USFS_roads=os.path.join(os.path.dirname(location_dictionary["roadsfc"]),"USFS_forest_roads")
                    # USFS_trails=os.path.join(os.path.dirname(location_dictionary["roadsfc"]),"USFS_forest_trails")
                    
                    # state_abbreviation_string="MN"
                    # state_FS_roads=os.path.join(os.path.dirname(location_dictionary["roadsfc"]),state_abbreviation_string+"_forest_roads")

                    # "mn_dnr_forest_roads" : opj(basedataDir, 'Basedata_' + outEPSG + '.gdb/mn_dnr_roads'),
                    # "us_fs_forest_roads" : opj(basedataDir, 'Basedata_' + outEPSG + '.gdb/us_fs_roads'),
                    # "us_fs_forest_trails" : opj(basedataDir, 'Basedata_' + outEPSG + '.gdb/us_fs_trails'),


                
                    
                
                else:
                    print("Processing mode not properly defined")



                
                #check if save directorys exist and if they don't make them

                if not os.path.exists(os.path.dirname(grid_order_path)):
                    os.makedirs(os.path.dirname(grid_order_path))

                if not os.path.exists(os.path.dirname(flowpaths_path)):
                    os.makedirs(os.path.dirname(flowpaths_path))

                if not os.path.exists(os.path.dirname(flowpath_lengths_path)):
                    os.makedirs(os.path.dirname(flowpath_lengths_path))

                #%%
                with arcpy.EnvManager(scratchWorkspace=processing_gdb, workspace=processing_gdb):
                    
                    arcpy.env.snapRaster=punched_dem_path
                    arcpy.env.cellSize=punched_dem_path

                    flow_direction_raster, flow_accumulation_raster, grid_order_raster, grid_order_threshold_raster = preprocessing_flow_rasters(input_DEM=punched_dem_path,grid_order_threshold=grid_order_threshold_value)
                    
                    
                    
                    # subcatchment_list=create_subcatchment_selection_list(subcatchments_feature=subcatchment_boundaries_path, ag_land_raster=ag_land, channels_feature=channel_path, sorting_type=land_area_sorting_method, min_percent_ag_land_threshold=minimum_landcover_percent)
                    # subcatchment_list=create_subcatchment_selection_list(subcatchments_feature=subcatchment_boundaries_path, forest_land_raster=forest_land, channels_feature=channel_path, processing_geodatabase=processing_gdb, sorting_type=land_area_sorting_method, min_percent_forest_land_threshold=minimum_landcover_percent)
                    
                    #preprocess the HUC12 level raw inputs
                    if terrain_type.upper()=="AGRICULTURE":
                        flow_end, ag_land, non_ag = preprocessing_make_flow_endpoints(field_boundaries_feature=field_boundaries_path,channels_feature=channel_path,flow_accumulation_raster=flow_accumulation_raster, flow_endpoints_raster_name="flow_ends", thresholded_grid_order=grid_order_threshold_raster, processing_geodatabase=processing_gdb)
                        included_land_raster=ag_land
                        # #make a flow direction raster that ends at the flow endpoints features and is cut off above the grid order threshold
                        # valid_flow_cells=arcpy.sa.Con(IsNull(flow_end),1)
                        # valid_flow_direction=arcpy.sa.ExtractByMask(in_raster=flow_direction_raster,in_mask_data=valid_flow_cells)
                        # valid_flow_start=arcpy.sa.Con(IsNull(buffered_flow_end),1)

                        # #make raster with flow accumulation 0 that is limited to ag land and use it to mask a random raster that will act as our potential flowpath start points
                        # flow_zero_raster = arcpy.sa.Con(in_conditional_raster=flow_accumulation_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
                        # flow_zero_ag_land_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=valid_flow_start)
                        # random_raster = arcpy.sa.CreateRandomRaster(seed_value=random_generator_seed_number, cell_size=flow_zero_raster, extent=flow_zero_raster)
                        # flow_zero_random_raster = arcpy.sa.ExtractByMask(in_raster=random_raster, in_mask_data=flow_zero_ag_land_raster)

                    elif terrain_type.upper()=="FOREST":
                        #print(landfire_canopy_raster,punched_dem_path,buffered_HUC_12_boundary,processing_gdb)
                        forest_canopy_cover_path=preprocessing_cut_landfire_to_HUC(canopy_cover_raster=landfire_canopy_raster,HUC_12_DEM=punched_dem_path,HUC_12_boundary=buffered_HUC_12_boundary,processing_geodatabase=processing_gdb)
                        #%%
                        flow_end_unbuffered, flow_end, forest_land, non_forest_land = preprocessing_make_forest_flow_endpoints(HUC_12_boundary=buffered_HUC_12_boundary, HUC_12_canopy_cover_raster=forest_canopy_cover_path,channels_feature=channel_path, OSM_roads_feature=OSM_roads,OSM_railroads_feature=OSM_railroads,OSM_water_feature=OSM_water,OSM_waterways_feature=OSM_waterways,USFS_roads_feature=USFS_roads,USFS_trails_feature=USFS_trails,state_forest_roads_feature=state_FS_roads, flow_accumulation_raster=flow_accumulation_raster, forest_flow_endpoints_raster_name="forest_flow_ends", forest_flow_endpoints_buffered_raster_name="buffered_forest_flow_ends", thresholded_grid_order=grid_order_threshold_raster, processing_geodatabase=processing_gdb)
                        included_land_raster=forest_land
                        #%%
                        #%%
                        #make a flow direction raster that ends at the flow endpoints features and is cut off above the grid order threshold
                        # valid_flow_cells=arcpy.sa.Con(IsNull(flow_end),1)
                        # valid_flow_direction=arcpy.sa.ExtractByMask(in_raster=flow_direction_raster,in_mask_data=valid_flow_cells)
                        # valid_flow_start=arcpy.sa.Con(IsNull(buffered_flow_end),1)

                        # #make raster with flow accumulation 0 that is limited to forest land and use it to mask a random raster that will act as our potential flowpath start points
                        # flow_zero_raster = arcpy.sa.Con(in_conditional_raster=flow_accumulation_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
                        # #flow_zero_forest_land_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=forest_land)
                        # flow_zero_forest_land_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=valid_flow_start)
                        # random_raster = arcpy.sa.CreateRandomRaster(seed_value=random_generator_seed_number, cell_size=flow_zero_raster, extent=flow_zero_raster)
                        # flow_zero_random_raster = arcpy.sa.ExtractByMask(in_raster=random_raster, in_mask_data=flow_zero_forest_land_raster)

                    subcatchment_list=create_subcatchment_selection_list(subcatchments_feature=subcatchment_boundaries_path, land_cover_raster=included_land_raster, 
                                                                        channels_feature=channel_path,processing_geodatabase=processing_gdb,
                                                                        minimum_subcatchment_size=minimum_subcatchment_area, sorting_type=land_area_sorting_method,
                                                                        subcatchments_upper_limit=subcatchtments_count_cutoff, min_land_cover_fraction=minimum_landcover_percent)
                
                    #make a flow direction raster that ends at the flow endpoints features and is cut off above the grid order threshold
                    valid_flow_cells=arcpy.sa.Con(IsNull(flow_end),1)
                    valid_flow_direction=arcpy.sa.ExtractByMask(in_raster=flow_direction_raster,in_mask_data=valid_flow_cells)
                    valid_flow_start=arcpy.sa.Con(IsNull(flow_end),1)

                    #make raster with flow accumulation 0 that is limited to ag land and use it to mask a random raster that will act as our potential flowpath start points
                    flow_zero_raster = arcpy.sa.Con(in_conditional_raster=flow_accumulation_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
                    flow_zero_land_cover_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=valid_flow_start)
                    random_raster = arcpy.sa.CreateRandomRaster(seed_value=random_generator_seed_number, cell_size=flow_zero_raster, extent=flow_zero_raster)
                    flow_zero_random_raster = arcpy.sa.ExtractByMask(in_raster=random_raster, in_mask_data=flow_zero_land_cover_raster)
        
                    #%%
                    #add zeros to the grid order raster for flow accumulation 0 cells (arcgis pro stream order tool only does grid order 1 or greater) and save out the fixed grid order raster
                    fixed_grid_order_raster = arcpy.sa.Con(in_conditional_raster=flow_accumulation_raster, in_true_raster_or_constant=0, in_false_raster_or_constant=grid_order_raster, where_clause="VALUE = 0")
                    fixed_grid_order_raster.save(grid_order_path)

                    
                    #variables to track processing progress and errors
                    progress_counter=0
                    progress_length=len(subcatchment_list)
                    errors_counter=0
                    subcatchment_errors_list=[]

                    #use the subcatchment list to loop through each subcatchement
                    for subcatchment in subcatchment_list:
                        
                        #print to the console to track progress
                        progress_counter+=1
                        print(f"Processing subcatchment {progress_counter} of {progress_length}")

                        #make a path name and boundary feature for the current subcatchment based off the watershed number (WSNO)
                        current_subcatchment=os.path.join(processing_gdb,f"selected_subcatchment_{subcatchment}")
                        arcpy.analysis.Select(in_features=subcatchment_boundaries_path, out_feature_class=current_subcatchment, where_clause=f"WSNO = {subcatchment}")

                        random_raster_processing_flag=0
                        random_raster_processing_tracker=0
                        #use the selected boundary feature to mask the inputs for picking and tracing a path
                        with arcpy.EnvManager(mask=current_subcatchment, extent=current_subcatchment):
                            #create the cell selection raster for the subcatchment
                            subcatchment_flow_zero_random_raster=arcpy.sa.ExtractByMask(in_raster=flow_zero_random_raster, in_mask_data=current_subcatchment)

                            while random_raster_processing_flag < flowpaths_per_subcatchment:
                                random_raster_processing_tracker+=1
                                print("Running random path attempt #"+str(random_raster_processing_tracker))    
                                try:
                                    #use the random cell selection raster to pick the maximum cell and track the optimal path to it along the D8 flow direction raster
                                    selceted_subcatchment_flow_zero_cell=arcpy.sa.Con(subcatchment_flow_zero_random_raster == subcatchment_flow_zero_random_raster.maximum, in_true_raster_or_constant = subcatchment)
                                    current_path = arcpy.sa.OptimalPathAsRaster(in_destination_data=selceted_subcatchment_flow_zero_cell, in_distance_accumulation_raster=punched_dem_path, in_back_direction_raster=valid_flow_direction)
                                    random_raster_processing_flag+=1
                                    if random_raster_processing_flag < flowpaths_per_subcatchment:
                                        subcatchment_flow_zero_random_raster=arcpy.sa.Con(subcatchment_flow_zero_random_raster!=subcatchment_flow_zero_random_raster.maximum, in_true_raster_or_constant=subcatchment_flow_zero_random_raster)
                                    
                                except:
                                    try:
                                        #try using use minimum cell if max fails
                                        selceted_subcatchment_flow_zero_cell=arcpy.sa.Con(subcatchment_flow_zero_random_raster == subcatchment_flow_zero_random_raster.minimum, in_true_raster_or_constant = subcatchment)
                                        current_path = arcpy.sa.OptimalPathAsRaster(in_destination_data=selceted_subcatchment_flow_zero_cell, in_distance_accumulation_raster=punched_dem_path, in_back_direction_raster=valid_flow_direction)
                                        random_raster_processing_flag+=1
                                        if random_raster_processing_flag < flowpaths_per_subcatchment:
                                            subcatchment_flow_zero_random_raster=arcpy.sa.Con((subcatchment_flow_zero_random_raster!=subcatchment_flow_zero_random_raster.maximum) & (subcatchment_flow_zero_random_raster!=subcatchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=subcatchment_flow_zero_random_raster)
                                    
                                    except:
                                        #if max and min both failed, remove max and min values and keep trying
                                        subcatchment_flow_zero_random_raster=arcpy.sa.Con((subcatchment_flow_zero_random_raster!=subcatchment_flow_zero_random_raster.maximum) & (subcatchment_flow_zero_random_raster!=subcatchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=subcatchment_flow_zero_random_raster)
                                        if random_raster_processing_tracker >= random_raster_iteration_limit:
                                            print(f"Failed on optimal path selection {random_raster_iteration_limit} times on subcatchment {subcatchment}, skipping it.")
                                            errors_counter+=1
                                            path_error = sys.exc_info()[0]
                                            subcatchment_errors_list.append([subcatchment,path_error])
                                            print(f"Optimal path selection error on subcatchment {subcatchment}:\r{path_error}")
                                            random_raster_processing_flag = flowpaths_per_subcatchment

                            #change the value of the pixels in the flowpath to the subcatchment number for easier tracking and visualization later and save it out
                            try:
                                the_path=arcpy.sa.Con(in_conditional_raster=current_path, in_true_raster_or_constant=int(subcatchment), where_clause="VALUE > 0")
                                save_path=os.path.join(processing_gdb, f"selected_flowpath_{subcatchment}")
                                the_path.save(save_path)

                                #mask the flow direction raster to just the current flowpath and tabulate and save the flow length
                                with arcpy.EnvManager(mask=the_path, extent=the_path):
                                    the_length=FlowLength(flow_direction_raster,"UPSTREAM")
                                    save_length=os.path.join(processing_gdb,f"selected_length_{subcatchment}")
                                    the_length.save(save_length)
                            except:
                                errors_counter+=1
                                path_error = sys.exc_info()[0]
                                subcatchment_errors_list.append([subcatchment,path_error])
                                print(f"Path saving or flow length error on subcatchment {subcatchment}:\r{path_error}")
                    
                    #find all the individual flowpath rasters for the selected subcatchments and join them into one raster
                    subcatchment_flowpath_rasters_list=arcpy.ListRasters("selected_flowpath*", "All")
                    all_flowpaths=arcpy.MosaicToNewRaster_management(input_rasters=subcatchment_flowpath_rasters_list, output_location=processing_directory_path, raster_dataset_name_with_extension="full_flowpaths.tif", pixel_type="32_BIT_SIGNED",number_of_bands=1)
                    
                    #cut off the portions of the flowpaths that trigger end conditions (non-ag land, null flow, null land use, grid order greater than the provided threshold, channel cells)
                    trimmed_flowpaths=arcpy.sa.ExtractByMask(in_raster=all_flowpaths, in_mask_data=valid_flow_cells)
                    trimmed_flowpaths.save(flowpaths_path)

                    #find all the individual flowpath length rasters for the selected subcatchments and join them into one raster
                    lengths_list=arcpy.ListRasters("selected_length*","ALL")
                    all_lengths=arcpy.MosaicToNewRaster_management(input_rasters=lengths_list, output_location=processing_directory_path, raster_dataset_name_with_extension="all_lengths.tif", pixel_type="32_BIT_FLOAT",number_of_bands=1)

                    #cut off the portions of the flowpath lengths that trigger end conditions (non-ag land, null flow, null land use, grid order greater than the provided threshold, channel cells)
                    trimmed_lengths=arcpy.sa.ExtractByMask(in_raster=all_lengths, in_mask_data=valid_flow_cells)
                    
                    #multiply by 100 to convert length to centimeters for Daryl's algorithm    
                    trimmed_lengths=Raster(trimmed_lengths)*100
                    trimmed_lengths.save(flowpath_lengths_path)

                    try:
                        flow_endpoints_raster_name=f"flow_endpoints_{current_HUC_12}.tif"
                        flow_endpoints_raster_path=os.path.join(processing_directory_path,flow_endpoints_raster_name)
                        temp_endpoints_raster_path=os.path.join(processing_directory_path,"temp_endpoints_raster.tif")
                        # arcpy.MosaicToNewRaster_management(input_rasters=flow_end, output_location=processing_directory_path, raster_dataset_name_with_extension=flow_endpoints_raster_name, pixel_type="32_BIT_FLOAT",number_of_bands=1)
                        arcpy.MosaicToNewRaster_management(input_rasters=flow_end, output_location=processing_directory_path, raster_dataset_name_with_extension="temp_endpoints_raster.tif", pixel_type="32_BIT_FLOAT",number_of_bands=1)
                        
                        flow_ends_fixed=arcpy.sa.Con(in_conditional_raster=temp_endpoints_raster_path, in_true_raster_or_constant=1, where_clause="VALUE > 0")
                        flow_ends_fixed.save(flow_endpoints_raster_path)
                    except:
                        print("Mosaic to new raster failed on flow endpoints mosaic dataset")

                    print(f"Total number of subcatchment errors for huc12 {current_HUC_12}: {errors_counter}")
            except:
                print(f"Error on HUC12 {current_HUC_12}, skipping")
                continue

end_time=datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')
print(f"Script ended at :{end_time}")
exit()
    # %%
