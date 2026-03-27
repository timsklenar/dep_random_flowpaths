# import os
# import sys
import pickle
import datetime
import platform
import numpy


# netid = os.getlogin()
# if netid == 'bkgelder':
#     sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Data_Sharing\\Scripts\\basics'))
# else:
#     sys.path.append(os.path.join('C:\\Users', netid, 'Box\\Scripts\\basics'))

import dem_functions2

def PathsDictionaryMaker(resolution:"dem resolution in meters",
                         huc12:"",
                         projection_WKID:"",
                         ACPFyear:""="2021",
                         interpType:"" = "mnmx18",
                         versioning_string:""="nrcs_gully_test6"):
    

    nowYmd = datetime.datetime.strftime(datetime.datetime.now(), '%Y_%m_%d_%H_%M_%S')

    locDict = dem_functions2.loadVariablesDict(platform.node(), ACPFyear, huc12, projection_WKID, interpType,
                                    int(resolution), nowYmd)
    
    locDictVer = dem_functions2.loadVariablesDict(platform.node(), ACPFyear, huc12, projection_WKID, interpType,
                                        int(resolution), nowYmd, versioning_string)
    return(locDict,locDictVer)

def write_list_pickle(a_list,file_path):
    assert isinstance(a_list, list), "not a list"
    assert isinstance(file_path,str), "file path not a string"
    
    # store list in binary file so 'wb' mode
    with open(file_path, 'wb') as fp:
        pickle.dump(a_list, fp)
        # print('Done writing list into a binary file')


def write_dict_pickle(a_dict,file_path):
    assert isinstance(a_dict, dict), "not a dictionary"
    assert isinstance(file_path,str), "file path not a string"
    # store list in binary file so 'wb' mode
    with open(file_path, 'wb') as fp:
        pickle.dump(a_dict, fp)
        print(f'Done writing dictionary into a binary file at: {file_path}')

def read_a_pickle(file_path):
    assert isinstance(file_path,str)
    # for reading also binary mode is important
    with open(file_path, 'rb') as fp:
        n_list = pickle.load(fp)
        return n_list
    
def TerrainIndexThresholdListMaker(minimum_value, maximum_value, step_size, decimal_precision):
    current_ti_list=numpy.arange(minimum_value,maximum_value+(step_size*0.1),step_size).tolist()
    fixed_ti_list=[]
    for each in current_ti_list:
        each = round(each,decimal_precision)
        fixed_ti_list.append(each)
        
    return(fixed_ti_list)