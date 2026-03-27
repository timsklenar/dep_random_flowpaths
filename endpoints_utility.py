
def preprocessing_make_flow_endpoints(field_boundaries_feature, channels_feature, flow_accumulation_raster, flow_endpoints_raster_name, 
                                      thresholded_grid_order, processing_geodatabase):
    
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
    
