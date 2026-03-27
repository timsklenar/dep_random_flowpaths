import json
import os

#a python dictionary containing sub dictionaries with the parameters needed for a random flowpath generation
#run. the run_list sub-dictionary contains a dictionary with keys of they mode to generate a flowpath in. Values
# can be either or both of "forest" and "agriculture". Each of these keys contains a sub-dictionary with key/s of the well-known ID (WKID) for
#the projection method of the output files.  These are typically in UTM zone 14 or 15 north (depending on where in 
#the DEP domain a run is being done) so will be 26914 or 26915 respectively, but can vary beyond these. Inside the
#WKID sub-dictionary is a list with the HUC12 codes for the desired watersheds as text strings.
#The second sub-dictionary is run_parameters and contains a dictionary with the variables needed to make
#the file names and directory locations of the input files by running Dr. Gelder's dem_functions2 script (the year
#of ACPF files, the type of DEM processing and the processing resolution in meters). 
#Lastly, the optional_run_parameters dictionary contains tweaks to the basic way DEP chooses random flowpaths:
#what grid order to cut off flowpaths, the minimum land cover threshold for a subcatchment to be considered, a seed
#number for the random raster generator for repeatablity, whether to sort subcatchments based on total land area 
#of the selected type or percent coverage in the case that a maximum number of subcatchments is being considered,
#the maximum 

processing_projection_dict={"run_list":{"forest":{"26915":["090300010701","090300010702","090300010703","090300010704","090300010706","090300010709"]}},
                            "run_parameters":{"ACPFyear": "2022","interpType" : "mean18","cellSize" : 3},
                            "optional_run_parameters":{"grid_order_threshold_value":4,"minimum_landcover_percent":0.25,"random_generator_seed":1985,"land_area_sorting_method":"PERCENT","number_of_flowpaths":1,"random_iterations_limit":20}}
run_parameters_json = json.dumps(processing_projection_dict)
run_parameters_file_path=os.path.join("C:\\Users\\idep2\\Desktop\\tim_stuff\\testing_grounds\\random_paths", "forest_huc12_runlist.json")#"102400060304_sca_10point_stats_results.json")
json_file = open(run_parameters_file_path,"w")
json_file.write(run_parameters_json)
json_file.close()
