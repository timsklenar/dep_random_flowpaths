import os
import sys
import arcpy
from arcpy.sa import *

#checkout extensions and set environment variables
arcpy.CheckOutExtension("spatial")
arcpy.env.overwriteOutput = True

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


def preprocessing_make_flow_endpoints(field_boundaries_feature, channels_feature, flow_accumulation_raster, flow_endpoints_raster_name, thresholded_grid_order, processing_geodatabase):
    
    #set up names, environment variables and rasters for possible flow end point inputs
    channel_temp="channels"
    HUC_12_field_boundaries_raster="fld_bndries"
    
    with arcpy.EnvManager(cellSize=flow_accumulation_raster, snapRaster=flow_accumulation_raster):
        projection_method=arcpy.Describe(flow_accumulation_raster).spatialReference
       
        arcpy.conversion.FeatureToRaster(channels_feature,'LINKNO', channel_temp)
        arcpy.conversion.FeatureToRaster(field_boundaries_feature, 'isAG', HUC_12_field_boundaries_raster)
        
        #combine all the possible enpoints: Null flow accumulation (flow spots that have weird issues where they form a circle), 
        # null land use (land that isn't coded as either ag nor non-ag), 
        # grid order threshold (land that is above the input threshold for distiguishing between sheet and rill and gulley erosion),
        # channel cells,
        # and cells coded as non-ag land
        
        HUC_12_channel_raster=arcpy.sa.Con(in_conditional_raster=channel_temp,in_true_raster_or_constant=1,in_false_raster_or_constant="",where_clause="VALUE > 0")
        null_flow_accumulation=arcpy.sa.Con(IsNull(flow_accumulation_raster), 1)
        null_land_use=arcpy.sa.Con(IsNull(HUC_12_field_boundaries_raster), 1)
        HUC_12_ag_land_raster=arcpy.sa.Con(in_conditional_raster=HUC_12_field_boundaries_raster, in_true_raster_or_constant=1, 
                                           in_false_raster_or_constant="", where_clause="VALUE <> 0")
        HUC_12_non_ag_land_raster=arcpy.sa.Con(in_conditional_raster=HUC_12_field_boundaries_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
        
        rasters_list=[HUC_12_channel_raster,null_flow_accumulation,null_land_use,HUC_12_non_ag_land_raster,thresholded_grid_order]
        
        arcpy.management.MosaicToNewRaster(input_rasters=rasters_list,output_location=processing_gdb,raster_dataset_name_with_extension=flow_endpoints_raster_name,
                                           coordinate_system_for_the_raster=projection_method,pixel_type="16_BIT_UNSIGNED",number_of_bands=1,mosaic_method="LAST")
    return(flow_endpoints_raster_name, HUC_12_ag_land_raster, HUC_12_non_ag_land_raster)


run_info=sys.argv

processing_gdb=run_info[1]
huc_12_dem=run_info[2]
grid_order_cap=run_info[3]
field_boundaries=run_info[4]
channels=run_info[5]
huc_12=run_info[6]
flow_endpoints_name=f"flow_endpoints_{huc_12}"
valid_flow_areas_name=f"valid_flowpath_area_{huc_12}"

if __name__ == '__main__':
    
    try:
        processing_directory_path=os.path.dirname(processing_gdb)
        print(processing_directory_path)
        processing_gdb_name=os.path.basename(processing_gdb)
        print(processing_gdb_name)
        if not os.path.exists(processing_directory_path):
            os.makedirs(processing_directory_path)
            arcpy.management.CreateFileGDB(processing_directory_path, processing_gdb_name)

        elif not os.path.exists(processing_gdb):
            arcpy.management.CreateFileGDB(processing_directory_path, processing_gdb_name)
            
        arcpy.env.workspace=processing_gdb
        arcpy.env.overwriteOutput = True
        arcpy.env.compression = "NONE"
        arcpy.env.snapRaster = huc_12_dem
        arcpy.env.cellSize = huc_12_dem
        arcpy.env.scratchWorkspace="memory\\"

        flow_direction, flow_accumulation, grid_order, grid_order_above_threshold=preprocessing_flow_rasters(huc_12_dem,grid_order_cap)
        flow_endpoints, ag_land_raster, non_ag_land_raster=preprocessing_make_flow_endpoints(field_boundaries,channels,flow_accumulation,
                                                                                            flow_endpoints_name,grid_order_above_threshold,
                                                                                            processing_gdb)
    
        valid_flow_areas=arcpy.sa.Con(IsNull(flow_endpoints),1)
        only_agland_flow = ExtractByMask(valid_flow_areas, ag_land_raster, "INSIDE")
        only_agland_flow.save(valid_flow_areas_name)

        arcpy.management.Delete("fld_bndries")
        arcpy.management.Delete("channels")
        arcpy.management.Delete("memory\\")
    
    except:
        print(f"Error on {run_info[1:]}, skipping")
        arcpy.management.Delete(processing_gdb)
        arcpy.management.Delete("memory\\")
        exit()
