import os
import shutil

huc12_list=["090300010603", "090300011301", "090300010602", "090300010601", "090300010605", "090300010802", "090300010604", "090300010302", "090300010401", "090300010506", "090300010904", "090300012101", "090300010503", "090300010806", "090300011003", "090300012402", "090300010404", "090300010709", "090300012006", "090300012401", "090300010701", "090300010702", "090300011004", "090300010804", "090300011207", "090300011005", "090300012102", "090300012603", "090300012604", "090300012403", "090300011303", "090300010505", "090300010805", "090300010403", "090300010501", "090300010607", "090300010402", "090300010303", "090300010704", "090300010901", "090300011201", "090300011302", "090300011002", "090300010705", "090300010908", "090300011006", "090300010606", "090300010907", "090300010906", "090300010905", "090300010801", "090300010902", "090300010803", "090300011304", "090300012500", "090300010703", "090300011007", "090300010706", "090300010504", "090300010708", "090300010707", "090300010903", "090300011001", "090300011103"]
root_dir=r"D:\DEP_tim_random_flowpath_update_testing\forest\09030001"
root_dir_list=os.listdir(root_dir)

print(root_dir_list)

for each in huc12_list:
    if each in root_dir_list:
        root_dir_list.remove(each)

    current_path=os.path.join(root_dir,each)
    if os.path.exists(current_path):
        current_tif_path=os.path.join(current_path,"all_lengths.tif")
        if not os.path.exists(current_tif_path):
            print(f"HUC12 {each} doesn't have a tif, deleting")
            shutil.rmtree(current_path)

print(f"List with elements removed is {root_dir_list}")

for canadian_huc in root_dir_list:
    ca_path=os.path.join(root_dir,canadian_huc)
    shutil.rmtree(ca_path)