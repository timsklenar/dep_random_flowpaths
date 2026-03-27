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

            # create selctor string to set limits on subcatchments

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
                print(subcatchment_sorting)

                

            elif sorting_type.upper() == "PERCENT":
                print("Subcatchments sorted by percent land cover area before thresholding")
                subcatchment_sorting=[[subcatchment[0]/subcatchment[2], subcatchment[1]] for subcatchment in subcatchment_sorting]    
                subcatchment_sorting=sorted(subcatchment_sorting, reverse=True)
                print(subcatchment_sorting)
                
                if min_land_cover_fraction is not None:
                    print(f"Subcatchments with less than {min_land_cover_fraction*100}% land cover are ignored")
                    subcatchment_sorting=[subcatchment for subcatchment in subcatchment_sorting if subcatchment[0]>=min_land_cover_fraction]
               
            
            else:
                print("Subcatchment sorting method not properly defined")
                exit()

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