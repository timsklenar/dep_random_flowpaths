import os
import arcpy
import subprocess
import multiprocessing as mp
import math
import datetime


arcpy.env.overwriteOutput=True
arcpy.CheckOutExtension("spatial")



total_start_time=datetime.datetime.now()


def runner_worker(run_params_list):
    try:
        start_time=datetime.datetime.now()
        processing_gdb=run_params_list[0]
        huc_12_dem=run_params_list[1]
        grid_order_cap=run_params_list[2]
        field_boundaries=run_params_list[3]
        channels=run_params_list[4]
        huc_12=run_params_list[5]
        
        print(f"Running {run_params_list}")

        run_list=["python", "excluded_areas_raster_maker.py", f"{processing_gdb}", f"{huc_12_dem}", f"{grid_order_cap}",f"{field_boundaries}",
                  f"{channels}",f"{huc_12}"]
        
        subprocess.run(run_list)
        end_time=datetime.datetime.now()
        time_diff=end_time-start_time
        time_diff_string=str(time_diff)
        print(f"Process run time for {run_params_list}: "+time_diff_string)
        
    except:
        print(f"an error occured on {run_params_list}")
        

#this is where you tell it which hucs to use, you could generate a list in a different script and load it here instead of the hardcoded one
hucs_list=["070801050307","070801050901","070801050902","070801050903"]

flattened_run_list=[]
                     
if __name__ == '__main__':

    for current_huc in hucs_list:
        huc12=current_huc
        huc8=current_huc[:8]


        #change the items in the list below if you want to use different path structure than what 
        # is on the DEP server (or if you want to use different versions of the acpf or dems)
        
        '''items in the list are the parameters the other script needs to run and are in this order:
        [full filepath for the geodatabase where the data will be processed and saved,
        full filepath for the location of the HUC 12 DEM,
        grid order threshold value (grid orders higher than this are excluded from consideration),
        full filepath for the field boundaries feature,
        full filepath for the channels feature,
        huc12 number'''
        
        flattened_run_list.append([f"D:\\DEP_tim_random_flowpath_update_testing\\excluded_areas\\{huc12}.gdb",
        f"M:\\DEP\\LiDAR_Current\\elev_PLib_mean18\\{huc8}\\ep3m{huc12}.tif",
        4,
        f"D:\\DEP\\Man_Data_ACPF\\dep_ACPF2022\\{huc8}\\idepACPF{huc12}.gdb\\FB{huc12}",
        f"D:\\DEP\\Man_Data_ACPF\\dep_ACPF2022\\{huc8}\\idepACPF{huc12}.gdb\\pdChnl_mean18_dem2013_3m_{huc12}",
        f"{huc12}"])
    
    cpus_to_use=math.floor(os.cpu_count()*(3/4))
    pool = mp.Pool(processes=cpus_to_use,maxtasksperchild=1)

    pool.map_async(func=runner_worker,iterable=flattened_run_list)
    
    pool.close()
    pool.join()
    
    total_end_time=datetime.datetime.now()
    total_time_diff=total_end_time-total_start_time
    print("Total run time: "+str(total_time_diff))



