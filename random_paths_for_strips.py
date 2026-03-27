#%%
import arcpy

import os
import sys
import datetime
import platform
sys.path.append(r"C:\git_repos\tsklenar\dep_utilities")
import tim_utils
from tim_utils import read_a_pickle,write_dict_pickle,write_list_pickle
from tim_utils import PathsDictionaryMakerGen2
#%%


# # connect to netid
# netid = os.getlogin()
# if netid == 'bkgelder':
#     sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Data_Sharing\\Scripts\\basics'))
# else:
#     sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Scripts\\basics'))

# import dem_functions2 as df

#checkout extensions and set environment variables
arcpy.env.overwriteOutput = True
arcpy.env.compression = "NONE"
arcpy.CheckOutExtension("spatial")
# arcpy.CheckOutExtension("ImageAnalyst")
from arcpy.sa import *

start_time=datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')
# sys.stdout = open(f"D:\\DEP_tim_random_flowpath_update_testing\\run_logs\\run_log_{start_time}.txt", "w")

#%%

# def preprocessing_flow_rasters(input_DEM,catchment):
#     with arcpy.EnvManager(cellSize=input_DEM, snapRaster=input_DEM):
#         catchment_DEM=ExtractByMask(input_DEM,catchment)
        
#         catchment_flow_direction = FlowDirection(in_surface_raster=catchment_DEM, force_flow="NORMAL",out_drop_raster='', flow_direction_type="D8")
#         catchment_flow_accumulation=FlowAccumulation(in_flow_direction_raster=catchment_flow_direction, in_weight_raster="", data_type="FLOAT", flow_direction_type="D8")
#         # HUC_12_grid_order=arcpy.sa.StreamOrder(HUC_12_flow_accumulation,HUC_12_flow_direction)
    
#         #Here I make the raster for areas of higher grid order than the provided threshold so later I can use an con statement and isnull to flip it.
#         #I did it this way because flow initiation cells (0 flow accumulation) are considered null by the stream order tool and so later for flowpath 
#         # limiting the initiation cells were getting dropped out
#         # HUC_12_above_grid_order_threshold=arcpy.sa.Con(in_conditional_raster=HUC_12_grid_order, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause=f"VALUE > {grid_order_threshold}")
    
#     return(catchment_flow_direction,catchment_flow_accumulation)

#%%

random_generator_seed_number=1985

base_dir=r"E:\tsklenar\flowpaths_for_kelly"#"M:\STRIPS2data_for_Tim\Watershed_boundaries\flowpaths_for_kelly"#"M:\\STRIPS2data_for_Tim\\Watershed_boundaries"

run_dict={}
names_list=["ARM","WOR","RHO","MCN"]

# dir_names = os.listdir(base_dir)
for name in names_list:
    if not os.path.isdir(os.path.join(base_dir,f"{name}.gdb")):
        arcpy.management.CreateFileGDB(base_dir,name)
    
    run_dict[name]=f"{name}.gdb"
    # for directory in dir_names:
    #     if name in directory and ".gdb" in directory:
    #         run_dict[name]=directory

print(run_dict)

errors_list=[]
treatments=["control","prairie"]#["prairie"]#["control","prairie"]


flowpaths_per_catchment = 16
errors_counter=0
random_raster_iteration_limit=50
#%%
##used to copy gdb rasters into .tifs in folders for each farm site

# for site_abbreviation, site_gdb in run_dict.items():
#     tif_folder=os.path.join(base_dir,site_abbreviation)
#     gdb_path=os.path.join(base_dir,site_gdb)
#     if not os.path.isdir(tif_folder):
#         os.makedirs(tif_folder)
#     with arcpy.EnvManager(workspace=gdb_path):
#         for each_trt in treatments:
#             sel_str=f"{each_trt}_selected_flowpath_*"
#             current_ras_list=arcpy.ListRasters(sel_str)
            

#             print(current_ras_list)
#             print(gdb_path)
#             for each_ras in current_ras_list:
#                 current_tif_path=os.path.join(tif_folder,f"{each_ras}.tif")
#                 arcpy.management.CopyRaster(each_ras,current_tif_path)
# with arcpy.EnvManager(workspace=os.path.join(base_dir,"DEM.gdb")):
#     dem_ras_list=arcpy.ListRasters()

trt_abbr=["TRT","CTL"]
trt_dict={"TRT":"prairie","CTL":"control"}

# source_dir=r"E:\kellynay\flowpaths_for_kelly"
# dir_list=os.listdir(source_dir)


# for site_abbreviation, site_gdb in run_dict.items():
#     current_gdb=os.path.join(base_dir,site_gdb)
#     src_gdb=''

#     for each_dir in dir_list:
#         if site_abbreviation in each_dir and ".gdb" in each_dir:
#             print(each_dir)
#             src_gdb=os.path.join(source_dir,each_dir)

#     with arcpy.EnvManager(workspace=src_gdb):
#         points_list=arcpy.ListFeatureClasses("point")
        

#     for each_pnt in points_list:
#         arcpy.management.CopyFeatures(each_pnt)

#     for treatment_abbreviation in trt_abbr:
#         boundary_name=f"{site_abbreviation}_{treatment_abbreviation}"

#         with arcpy.EnvManager(workspace=current_gdb):
#             new_bounday_name=f"{trt_dict[treatment_abbreviation]}_boundary"

#             arcpy.management.CopyFeatures(os.path.join(src_gdb,boundary_name))
            

# for site_abbreviation, site_gdb in run_dict.items():

#     current_gdb=os.path.join(base_dir,site_gdb)
#     for treatment_abbreviation in trt_abbr:
#         dem_gdb=os.path.join(base_dir,"DEM.gdb")        
#         dem_name=f"{site_abbreviation}_{treatment_abbreviation}_2m"
#         dem_path=os.path.join(dem_gdb,dem_name)
#         with arcpy.EnvManager(workspace=current_gdb):
#             new_name=f"buffered_dem_{trt_dict[treatment_abbreviation]}_2m"
#             arcpy.management.CopyRaster(dem_path,new_name)
errors_list=[["ARM","control"],["MCN","prairie"]]


for site_abbreviation, site_gdb in run_dict.items():

    current_gdb=os.path.join(base_dir,site_gdb)
    for treatment_abbreviation,treatment_type in trt_dict.items():
        # try:
        if [site_abbreviation,treatment_type] in errors_list:
            with arcpy.EnvManager(workspace=current_gdb):
                current_dem_name=f"buffered_dem_{treatment_type}_2m"
                current_fd_name=f"fd_{treatment_type}_2m"
                current_fa_name=f"fa_{treatment_type}_2m"
                current_boundary=f"{site_abbreviation}_{treatment_abbreviation}"
                current_extracted_fa=f"{treatment_abbreviation}_extracted_fa"
                current_point_ftr=f"point_{treatment_type}"
                current_point_raster=f"snap_{treatment_type}"
                current_ws=f"ws_{treatment_type}"
                current_extracted_dem=f"clipped_dem_{treatment_type}"
                with arcpy.EnvManager(snapRaster=current_dem_name,extent=current_dem_name):
                    clipped_dem_ras=ExtractByMask(current_dem_name,current_boundary,"INSIDE",current_dem_name)
                    fd_ras=arcpy.sa.FlowDirection(clipped_dem_ras,"NORMAL",'',"D8")
                    fd_ras.save(current_fd_name)
                    fa_ras=arcpy.sa.FlowAccumulation(in_flow_direction_raster=fd_ras,flow_direction_type="D8")
                    fa_ras.save(current_fa_name)
                    # extracted_fa=ExtractByMask(fa_ras,current_boundary,"INSIDE")
                    # extracted_fa.save(current_extracted_fa)
                    snapped_point=SnapPourPoint(current_point_ftr,fa_ras,100)#extracted_fa,100)
                    snapped_point.save(current_point_raster)
                    watershed_ras=Watershed(fd_ras,snapped_point)
                    watershed_ras.save(current_ws)
                    extracted_fa_ras=ExtractByMask(fa_ras,watershed_ras)#extracted_fa,watershed_ras)
                    extracted_fa_ras.save(f"extracted_ws_fa_{treatment_type}")
                    flow_zero_raster = Con(in_conditional_raster=extracted_fa_ras, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
                # flow_zero_land_cover_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=valid_flow_start)
                    random_raster = CreateRandomRaster(seed_value=random_generator_seed_number, cell_size=flow_zero_raster, extent=flow_zero_raster)
                    catchment_flow_zero_random_raster=ExtractByMask(in_raster=random_raster, in_mask_data=flow_zero_raster)
                # catchment_flow_zero_random_raster = ExtractByMask(in_raster=flow_zero_random_raster, in_mask_data=flow_zero_land_cover_raster)

                    random_raster_processing_flag=0
                    random_raster_processing_tracker=0

                    
                    # with arcpy.EnvManager(mask=current_subcatchment, extent=current_subcatchment):
                    #     #create the cell selection raster for the subcatchment
                    #     subcatchment_flow_zero_random_raster=arcpy.sa.ExtractByMask(in_raster=flow_zero_random_raster, in_mask_data=current_subcatchment)

                    while random_raster_processing_flag < flowpaths_per_catchment:
                        random_raster_processing_tracker+=1
                        print(f"Running random path attempt #{random_raster_processing_tracker}")    
                        try:
                            print("trying max")
                            #use the random cell selection raster to pick the maximum cell and track the optimal path to it along the D8 flow direction raster
                            selceted_catchment_flow_zero_cell=Con(catchment_flow_zero_random_raster == catchment_flow_zero_random_raster.maximum, in_true_raster_or_constant = random_raster_processing_tracker)
                            current_path = OptimalPathAsRaster(in_destination_data=selceted_catchment_flow_zero_cell, in_distance_accumulation_raster=clipped_dem_ras, in_back_direction_raster=fd_ras)
                            random_raster_processing_flag+=1
                            if random_raster_processing_flag < flowpaths_per_catchment:
                                catchment_flow_zero_random_raster=Con(catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum, in_true_raster_or_constant=catchment_flow_zero_random_raster)
                            
                        except:
                            print("max failed, trying min")
                            try:
                                #try using use minimum cell if max fails
                                selceted_catchment_flow_zero_cell=Con(catchment_flow_zero_random_raster == catchment_flow_zero_random_raster.minimum, in_true_raster_or_constant = random_raster_processing_tracker)
                                current_path = OptimalPathAsRaster(in_destination_data=selceted_catchment_flow_zero_cell, in_distance_accumulation_raster=clipped_dem_ras, in_back_direction_raster=fd_ras)
                                random_raster_processing_flag+=1
                                if random_raster_processing_flag < flowpaths_per_catchment:
                                    catchment_flow_zero_random_raster=Con((catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum) & (catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=catchment_flow_zero_random_raster)
                            
                            except:
                                print("max and min failed, trying again")
                                #if max and min both failed, check if we've hit max iterations, if not remove max and min values and keep trying
                                if random_raster_processing_tracker >= random_raster_iteration_limit:
                                    print(f"Failed on optimal path selection {random_raster_iteration_limit} times on catchment {site_abbreviation}_{treatment_type}, skipping it.")
                                    errors_counter+=1
                                    path_error = sys.exc_info()[0]
                                    errors_list.append([site_abbreviation,treatment_type,path_error])
                                    print(f"Optimal path selection error on catchment {site_abbreviation}_{treatment_type}:\r{path_error}")
                                    random_raster_processing_flag = flowpaths_per_catchment
                                else:
                                    catchment_flow_zero_random_raster=Con((catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum) & (catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=catchment_flow_zero_random_raster)
                                


                        #change the value of the pixels in the flowpath to the catchment number for easier tracking and visualization later and save it out
                        try:
                            print(f"trying to save {treatment_type}_selected_flowpath_{random_raster_processing_flag}")
                            the_path=Con(in_conditional_raster=current_path, in_true_raster_or_constant=int(random_raster_processing_flag), where_clause="VALUE > 0")
                            # save_path=os.path.join(site_gdb, f"selected_flowpath_{random_raster_processing_flag}")
                            the_path.save(f"{treatment_type}_selected_flowpath_{random_raster_processing_flag}")

                            #mask the flow direction raster to just the current flowpath and tabulate and save the flow length
                            # with arcpy.EnvManager(mask=the_path, extent=the_path):
                            #     the_length=FlowLength(flow_direction_raster,"UPSTREAM")
                            #     save_length=os.path.join(processing_gdb,f"selected_length_{subcatchment}")
                            #     the_length.save(save_length)
                        except:
                            print("save failed, trying again")
                            errors_counter+=1
                            path_error = sys.exc_info()[0]
                            errors_list.append([site_abbreviation,treatment_type,path_error])
                            print(f"Path saving or flow length error on catchment {site_abbreviation}_{treatment_type}_flowpath_{random_raster_processing_flag}: {path_error}")
                            random_raster_processing_flag-=1
        # except:
        #     print(f"Error on {site_abbreviation} and {treatment_type}, moving on")
        #     continue
        # %%
        

# #%%
# for site_abbreviation, site_gdb in run_dict.items():

#     current_gdb=os.path.join(base_dir,site_gdb)
#     huc12=site_gdb[4:16]
                
#     with arcpy.EnvManager(scratchWorkspace=current_gdb, workspace=current_gdb):
#         # node = platform.node()
#         # ACPFyear = "2022" 
#         # interpType = "mean18"
#         cellSize = 2#3
#         # projection_method=arcpy.Describe("FlowAcc_huc12").spatialReference
#         # srOutCode=str(projection_method.factoryCode)

#         # nowYmd = datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')
                
#         # location_dictionary,location_dictionary_versioned =  PathsDictionaryMakerGen2(cellSize,huc12,srOutCode,ACPFyear,interpType,versioning_string="dummy")#df.loadVariablesDict(node, ACPFyear, huc12, srOutCode, interpType, cellSize, nowYmd)

#         # print(location_dictionary["pElevFile"])

#         for treatment_type in treatments:
#             catchment_raster=f"ws_{treatment_type}_{cellSize}m"
#             flow_direction_raster=f"FlowDir_{treatment_type}_{cellSize}m"
#             flow_accumulation_raster=ExtractByMask("FlowAcc_huc12",catchment_raster)
#             punched_dem_name=f"dem_{treatment_type}_{cellSize}m"
#             with arcpy.EnvManager(cellSize=flow_direction_raster,snapRaster=flow_direction_raster):
#                 punched_dem_path=ExtractByMask(location_dictionary["pElevFile"],catchment_raster)
                
#                 punched_dem_path.save(punched_dem_name)

#             flow_zero_raster = Con(in_conditional_raster=flow_accumulation_raster, in_true_raster_or_constant=1, in_false_raster_or_constant="", where_clause="VALUE = 0")
#             # flow_zero_land_cover_raster = arcpy.sa.ExtractByMask(in_raster=flow_zero_raster, in_mask_data=valid_flow_start)
#             random_raster = CreateRandomRaster(seed_value=random_generator_seed_number, cell_size=flow_zero_raster, extent=flow_zero_raster)
#             catchment_flow_zero_random_raster=ExtractByMask(in_raster=random_raster, in_mask_data=flow_zero_raster)
#             # catchment_flow_zero_random_raster = ExtractByMask(in_raster=flow_zero_random_raster, in_mask_data=flow_zero_land_cover_raster)

#             random_raster_processing_flag=0
#             random_raster_processing_tracker=0

            
#             # with arcpy.EnvManager(mask=current_subcatchment, extent=current_subcatchment):
#             #     #create the cell selection raster for the subcatchment
#             #     subcatchment_flow_zero_random_raster=arcpy.sa.ExtractByMask(in_raster=flow_zero_random_raster, in_mask_data=current_subcatchment)

#             while random_raster_processing_flag < flowpaths_per_catchment:
#                 random_raster_processing_tracker+=1
#                 print(f"Running random path attempt #{random_raster_processing_tracker}")    
#                 try:
#                     print("trying max")
#                     #use the random cell selection raster to pick the maximum cell and track the optimal path to it along the D8 flow direction raster
#                     selceted_catchment_flow_zero_cell=Con(catchment_flow_zero_random_raster == catchment_flow_zero_random_raster.maximum, in_true_raster_or_constant = random_raster_processing_tracker)
#                     current_path = OptimalPathAsRaster(in_destination_data=selceted_catchment_flow_zero_cell, in_distance_accumulation_raster=punched_dem_path, in_back_direction_raster=flow_direction_raster)
#                     random_raster_processing_flag+=1
#                     if random_raster_processing_flag < flowpaths_per_catchment:
#                         catchment_flow_zero_random_raster=Con(catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum, in_true_raster_or_constant=catchment_flow_zero_random_raster)
                    
#                 except:
#                     print("max failed, trying min")
#                     try:
#                         #try using use minimum cell if max fails
#                         selceted_catchment_flow_zero_cell=Con(catchment_flow_zero_random_raster == catchment_flow_zero_random_raster.minimum, in_true_raster_or_constant = random_raster_processing_tracker)
#                         current_path = OptimalPathAsRaster(in_destination_data=selceted_catchment_flow_zero_cell, in_distance_accumulation_raster=punched_dem_path, in_back_direction_raster=flow_direction_raster)
#                         random_raster_processing_flag+=1
#                         if random_raster_processing_flag < flowpaths_per_catchment:
#                             catchment_flow_zero_random_raster=Con((catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum) & (catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=catchment_flow_zero_random_raster)
                    
#                     except:
#                         print("max and min failed, trying again")
#                         #if max and min both failed, check if we've hit max iterations, if not remove max and min values and keep trying
#                         if random_raster_processing_tracker >= random_raster_iteration_limit:
#                             print(f"Failed on optimal path selection {random_raster_iteration_limit} times on catchment {site_abbreviation}_{treatment_type}, skipping it.")
#                             errors_counter+=1
#                             path_error = sys.exc_info()[0]
#                             errors_list.append([site_abbreviation,treatment_type,path_error])
#                             print(f"Optimal path selection error on catchment {site_abbreviation}_{treatment_type}:\r{path_error}")
#                             random_raster_processing_flag = flowpaths_per_catchment
#                         else:
#                             catchment_flow_zero_random_raster=Con((catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.maximum) & (catchment_flow_zero_random_raster!=catchment_flow_zero_random_raster.minimum), in_true_raster_or_constant=catchment_flow_zero_random_raster)
                        


#                 #change the value of the pixels in the flowpath to the catchment number for easier tracking and visualization later and save it out
#                 try:
#                     print(f"trying to save {treatment_type}_selected_flowpath_{random_raster_processing_flag}")
#                     the_path=Con(in_conditional_raster=current_path, in_true_raster_or_constant=int(random_raster_processing_flag), where_clause="VALUE > 0")
#                     # save_path=os.path.join(site_gdb, f"selected_flowpath_{random_raster_processing_flag}")
#                     the_path.save(f"{treatment_type}_{cellSize}m_selected_flowpath_{random_raster_processing_flag}")

#                     #mask the flow direction raster to just the current flowpath and tabulate and save the flow length
#                     # with arcpy.EnvManager(mask=the_path, extent=the_path):
#                     #     the_length=FlowLength(flow_direction_raster,"UPSTREAM")
#                     #     save_length=os.path.join(processing_gdb,f"selected_length_{subcatchment}")
#                     #     the_length.save(save_length)
#                 except:
#                     print("save failed, trying again")
#                     errors_counter+=1
#                     path_error = sys.exc_info()[0]
#                     errors_list.append([site_abbreviation,treatment_type,path_error])
#                     print(f"Path saving or flow length error on catchment {site_abbreviation}_{treatment_type}_flowpath_{random_raster_processing_flag}: {path_error}")
#                     random_raster_processing_flag-=1
# # %%
