from ast import If
from eccodes import *
import pandas as pd
from calendar import monthrange
import traceback
import sys
from synop_codes.converter_fun import getStationInformationFromDB

cpt = {
    'year' :1,
    'month': 1,
    'day': 1,
    'hour': 1,
    'timePeriod': 1,
    'first_order_statistics' : 1,
    'height_of_sensor' : 1,
    'air_temp' : 1,
    'nbr_missing_values' : 1,
    'nbr_missing_entities' : 1,
    'condition_days_nbr_follows': 1,
    'total_nbr_respect_accumulation_average':1,
    'occurence_qualifier': 1
}


def getStationInformation (stationID) :

    try :

        stations = pd.read_csv('climat_codes/station.csv',sep=';')
        infos = {

            "stationID" : stationID,
            "stationName" : stations.loc[stations['station_id'] == int(stationID),'name'].values[0],
            "latitude" : stations.loc[stations['station_id'] == int(stationID),'lat'].values[0],
            "longitude" : stations.loc[stations['station_id'] == int(stationID),'lon'].values[0],
            "stationheightGMSL" : stations.loc[stations['station_id'] == int(stationID),'ground_elevation'].values[0],
            "barometerheightGMSL" : stations.loc[stations['station_id'] == int(stationID),'station_elevation'].values[0],
            "temperatureSensorheightGMSL": 2, 
            "windSensorheightGMSL": 10, 
            "precipitationSensorheightGMSL": 2, 
            "wigosIdentifierSeries" :0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : stationID,
            "instrumentationForWindMeasurement" : 8, 
            "stationType": 1,
            "observingMethodForExtremeTemperatures": 1
        }
        return infos

    except :
        infos = {

            "stationID" : stationID,
            "stationName" : "",
            "latitude" : 0,
            "longitude" : 0,
            "stationheightGMSL" : 0,
            "barometerheightGMSL" : 0,
            "temperatureSensorheightGMSL": 2, 
            "windSensorheightGMSL": 10, 
            "precipitationSensorheightGMSL": 2, 
            "wigosIdentifierSeries" :0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : stationID,
            "instrumentationForWindMeasurement" : 8,
            "stationType": 1,
            "observingMethodForExtremeTemperatures": 1
        }
        return infos

    
def bufr_encode(encoded_messages, typicalYear, typicalMonth, file_path, header_compilation):
    ibufr = codes_bufr_new_from_samples('BUFR4')
    
    #BUFR header
    codes_set(ibufr, 'edition', 4)
    codes_set(ibufr, 'masterTableNumber', 0)
    codes_set(ibufr, 'bufrHeaderCentre', 21) # 21 for Algiers
    codes_set(ibufr, 'bufrHeaderSubCentre', 0)
    codes_set(ibufr, 'updateSequenceNumber', 0) #Update sequence number (0 for original messages, incremented by 1 for updates)
    codes_set(ibufr, 'dataCategory', 0) # 0 for Surface data - land
    codes_set(ibufr, 'internationalDataSubCategory', 20) # for CLIMAT
    codes_set(ibufr, 'dataSubCategory', 0) # ?
    codes_set(ibufr, 'masterTablesVersionNumber', 28) # OK
    codes_set(ibufr, 'localTablesVersionNumber', 0)
    # set the YMD
    codes_set(ibufr, 'typicalYear', typicalYear)
    codes_set(ibufr, 'typicalMonth', typicalMonth)
    codes_set(ibufr, 'typicalDay', 1)
    codes_set(ibufr, 'typicalHour', 0)
    codes_set(ibufr, 'typicalMinute', 0)
    codes_set(ibufr, 'typicalSecond', 0)
    codes_set(ibufr, 'numberOfSubsets', len(encoded_messages)) # nbr of compressed message; encoded_messages contains only CLIMAT messages != NIL
    codes_set(ibufr, 'observedData', 1) # 0 for other data
    codes_set(ibufr, 'compressedData', 0) # 1 for non compressed data
    # Create the structure of the data section
    ivalues = (301150, 307073,) # 301150 is special WIGOS sequence, 307073 is unexpanded Descriptor of bufrTemplate=CLIMAT
    codes_set_array(ibufr, 'unexpandedDescriptors', ivalues)
    # repeat: loop over messages
    rank = 0
    for i in range(len(encoded_messages)):
        infos_dict = encoded_messages[i]['codes']
        if infos_dict != None : # the tac's content should respect climat format 
            rank += 1 
            station_data = getStationInformationFromDB(infos_dict["identification_section"]["station"])
            codes_set(ibufr, '#{0}#wigosIdentifierSeries'.format(rank), station_data["wigosIdentifierSeries"]) 
            codes_set(ibufr, '#{0}#wigosIssuerOfIdentifier'.format(rank), station_data["wigosIssuerOfIdentifier"]) 
            codes_set(ibufr, '#{0}#wigosIssueNumber'.format(rank), station_data["wigosIssueNumber"]) 
            codes_set(ibufr, '#{0}#wigosLocalIdentifierCharacter'.format(rank), station_data["wigosLocalIdentifierCharacter"])
            codes_set(ibufr, '#{0}#blockNumber'.format(rank), int(infos_dict["identification_section"]["station"][0:2]))
            codes_set(ibufr, '#{0}#stationNumber'.format(rank), int(infos_dict["identification_section"]["station"][2:5]))
            codes_set(ibufr, '#{0}#stationOrSiteName'.format(rank), station_data["stationName"])
            codes_set(ibufr, '#{0}#stationType'.format(rank), station_data["stationType"]) # Code table for element 002001 (TYPE OF STATION)
            codes_set(ibufr, '#{0}#year'.format(cpt["year"]), infos_dict["identification_section"]["year"])
            cpt["year"] += 1
            codes_set(ibufr, '#{0}#month'.format(cpt["month"]), infos_dict["identification_section"]["month"])
            cpt["month"] += 1
            codes_set(ibufr, '#{0}#day'.format(cpt["day"]), 1)
            cpt["day"] += 1
            codes_set(ibufr, '#{0}#hour'.format(cpt["hour"]), 0)
            cpt["hour"] += 1
            codes_set(ibufr, '#{0}#minute'.format(rank), 0)
            codes_set(ibufr, '#{0}#latitude'.format(rank), station_data["latitude"])
            codes_set(ibufr, '#{0}#longitude'.format(rank), station_data["longitude"])
            codes_set(ibufr, '#{0}#heightOfStationGroundAboveMeanSeaLevel'.format(rank), station_data["stationheightGMSL"]) # elevation
            ''' section 1: monthly data section'''  
            try:
                codes_set(ibufr, '#{0}#heightOfBarometerAboveMeanSeaLevel'.format(rank), station_data["barometerheightGMSL"])
            except:
                pass
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), 0) #unit == hour
            cpt["timePeriod"] += 1
            # BUG month range
            days_nbr = int(monthrange(infos_dict["identification_section"]["year"], infos_dict["identification_section"]["month"])[1])
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), days_nbr) #unit == day # ca depend du mois: monthrange(year, month)
            cpt["timePeriod"] += 1
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 4) # MEAN VALUE
            cpt["first_order_statistics"] += 1
            codes_set(ibufr, '#{0}#pressure'.format(2 * rank -1), CODES_MISSING_DOUBLE) # todo
            if 'monthly_data_section' in infos_dict:
                if "group1" in infos_dict["monthly_data_section"]:
                    pressure_station_level = infos_dict["monthly_data_section"]["group1"]["pressure_station_level"] 
                    codes_set(ibufr, '#{0}#nonCoordinatePressure'.format(2 * rank -1), pressure_station_level) # unit == Pa
                else:
                    codes_set(ibufr, '#{0}#nonCoordinatePressure'.format(2 * rank -1), CODES_MISSING_DOUBLE)
            
                if "group2" in infos_dict["monthly_data_section"]:
                    if "pressure_sea_level" in infos_dict["monthly_data_section"]["group2"]:
                        codes_set(ibufr, '#{0}#pressureReducedToMeanSeaLevel'.format(2 * rank -1), infos_dict["monthly_data_section"]["group2"]["pressure_sea_level"])
                    elif "geopotential" in infos_dict["monthly_data_section"]["group2"]:
                        codes_set(ibufr, '#{0}#nonCoordinateGeopotentialHeight'.format(2 * rank -1), infos_dict["monthly_data_section"]["group2"]["geopotential"]) 
            else:
                codes_set(ibufr, '#{0}#nonCoordinatePressure'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#pressureReducedToMeanSeaLevel'.format(2 * rank -1), CODES_MISSING_DOUBLE) 
                codes_set(ibufr, '#{0}#nonCoordinateGeopotentialHeight'.format(2 * rank -1), CODES_MISSING_DOUBLE) 
            ##################################################################################################
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["temperatureSensorheightGMSL"]) # temperature
            except:
                pass
            cpt["height_of_sensor"] += 1
            if 'monthly_data_section' in infos_dict:
                if "group3" in infos_dict["monthly_data_section"]:
                    air_temperature_value = infos_dict["monthly_data_section"]["group3"]["air_temperature_value"]
                    deviation_value = infos_dict["monthly_data_section"]["group3"]["deviation_value"]

                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), air_temperature_value)
                    cpt["air_temp"] += 1
                    if deviation_value == "///": 
                        codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                    else:
                        codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank -1), deviation_value)
                else:
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_DOUBLE)
                    cpt["air_temp"] += 1
                    codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank -1), CODES_MISSING_DOUBLE)
            else:
                codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_DOUBLE)
                cpt["air_temp"] += 1
                codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank -1), CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank -1), 15) # 15 indicates missing value
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format(2 * rank -1), 18)
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank -1), 6) 
            if 'extreme_values' in infos_dict:
                if "group7" in infos_dict["extreme_values"]: # check the last group of the last section
                    max_extreme_temp_time = infos_dict["extreme_values"]["group7"]["max_extreme_temp_time"]
                    min_extreme_temp_time = infos_dict["extreme_values"]["group7"]["min_extreme_temp_time"] 
                    reading_type = infos_dict["extreme_values"]["group7"]["reading_type"] 
                    if max_extreme_temp_time != "//":
                        codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format(2 * rank -1), int(max_extreme_temp_time))
                    
                    if min_extreme_temp_time != "//":
                        codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank -1), int(min_extreme_temp_time)) 
                    if reading_type != "/": 
                        codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank -1), int(reading_type))   
            else:
                codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank -1), CODES_MISSING_DOUBLE)
            if 'monthly_data_section' in infos_dict:
                if "group4" in infos_dict["monthly_data_section"]:
                    MAX_daily_temperature_value = infos_dict["monthly_data_section"]["group4"]["MAX_daily_temperature_value"]
                    MIN_daily_temperature_value = infos_dict["monthly_data_section"]["group4"]["MIN_daily_temperature_value"]
                    if MAX_daily_temperature_value == "///":
                        codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                    else:
                        codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), MAX_daily_temperature_value)

                    if MIN_daily_temperature_value == "///":
                        codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                    else:
                        codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), MIN_daily_temperature_value)
                else:
                    codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                    codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)

                if "group5" in infos_dict["monthly_data_section"]:
                    codes_set(ibufr, '#{0}#vapourPressure'.format(2 * rank -1), infos_dict["monthly_data_section"]["group5"]["vapour_pressure"])
                else:
                    codes_set(ibufr, '#{0}#vapourPressure'.format(2 * rank -1), CODES_MISSING_DOUBLE)            
            else:
                codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#vapourPressure'.format(2 * rank -1), CODES_MISSING_DOUBLE)
            ###################################################################################
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), CODES_MISSING_LONG) # Code table for element 008023; elle revient sur daily Mean Temperature Standard Deviation
            cpt["first_order_statistics"] += 1
            codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), CODES_MISSING_DOUBLE)
            cpt["height_of_sensor"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 1) # PRESSURE
            cpt["nbr_missing_values"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 2)  # AIR TEMPERATURE 
            cpt["nbr_missing_values"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 4) # VAPOUR PRESSURE
            cpt["nbr_missing_values"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 7) # MAX TEMPERATURE
            cpt["nbr_missing_values"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 8) # MIN TEMPERATURE
            cpt["nbr_missing_values"] += 1            
            ''' concerns CLIMAT FM 71 - X
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 3)  # EXTREME AIR TEMPERATURE 
            cpt["nbr_missing_values"] += 1            
            '''
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 6) # SUNSHINE DURATION
            cpt["nbr_missing_values"] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 5)  # PRECIPITATION 
            cpt["nbr_missing_values"] += 1
            if "monthly_data_section" in infos_dict:
                if "missing_days_group8" in infos_dict["monthly_data_section"]:
                    pressure = infos_dict["monthly_data_section"]["missing_days_group8"]["pressure"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), pressure)
                    cpt['nbr_missing_entities'] +=  1
                    temperature = infos_dict["monthly_data_section"]["missing_days_group8"]["air_temperature"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), temperature)
                    cpt['nbr_missing_entities'] +=  1
                if "missing_days_group9" in infos_dict["monthly_data_section"]:
                    vapour_pressure = infos_dict["monthly_data_section"]["missing_days_group9"]["vapour_pressure"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), vapour_pressure)
                    cpt['nbr_missing_entities'] +=  1
                if "missing_days_group8" in infos_dict["monthly_data_section"]:
                    ''' concerns CLIMAT FM 71 - X
                    extreme_air_temperature = infos_dict["monthly_data_section"]["missing_days_group8"]["extreme_air_temperature"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), extreme_air_temperature)
                    cpt['nbr_missing_entities'] +=  1'''
                    max_temp = infos_dict["monthly_data_section"]["missing_days_group8"]["max_temperature"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), max_temp)
                    cpt['nbr_missing_entities'] +=  1

                    min_temp = infos_dict["monthly_data_section"]["missing_days_group8"]["min_temperature"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), min_temp)
                    cpt['nbr_missing_entities'] +=  1

                if "missing_days_group9" in infos_dict["monthly_data_section"]:
                    
                    sunshine_duration = infos_dict["monthly_data_section"]["missing_days_group9"]["sunshine_duration"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), sunshine_duration)
                    cpt['nbr_missing_entities'] +=  1

                    precipitation = infos_dict["monthly_data_section"]["missing_days_group9"]["precipitation"]
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), precipitation)
                    cpt['nbr_missing_entities'] +=  1
            
                if "group7" in infos_dict["monthly_data_section"]:
                    total_sunshine = infos_dict["monthly_data_section"]["group7"]["total_sunshine"]
                    codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 2), total_sunshine)
                    total_sunshine_percent = infos_dict["monthly_data_section"]["group7"]["total_sunshine_percent"]
                    if total_sunshine_percent == "///":
                        codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 1), CODES_MISSING_LONG)
                    else:
                        codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 1), int(total_sunshine_percent))
                else:
                    codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 2), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 1), CODES_MISSING_LONG)            
            else:
                for k in range(6):
                    codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    cpt['nbr_missing_entities'] +=  1
                codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 2), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#totalSunshine'.format(3 * rank - 1), CODES_MISSING_LONG)               

            ###################################################################################
            '''section 3: days_nbr_beyond_thresholds section'''
        
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 0) # MEAN WIND SPEED OVER 10-MINUTES PERIOD OBSERVED OR RECORDED" EQUAL TO OR MORE THAN 10 M/S
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 1) # MEAN WIND SPEED EQUAL TO OR MORE THAN 20 M/S
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 2) # MEAN WIND SPEED EQUAL TO OR MORE THAN 30 M/S
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 3) # MAXIMUM TEMPERATURE LESS THAN 273.2 K
            cpt["condition_days_nbr_follows"] += 1

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 4) # MAXIMUM TEMPERATURE EQUAL TO OR MORE THAN 298.2 K 
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 5) # MAXIMUM TEMPERATURE EQUAL TO OR MORE THAN 303.2 K        
            cpt["condition_days_nbr_follows"] += 1

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 6) # MAXIMUM TEMPERATURE EQUAL TO OR MORE THAN 308.2 K
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 7) # MAXIMUM TEMPERATURE EQUAL TO OR MORE THAN 313.2 K
            cpt["condition_days_nbr_follows"] += 1

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 8) # MINIMUM TEMPERATURE LESS THAN 273.2 K
            cpt["condition_days_nbr_follows"] += 1

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 16) # SNOW DEPTH MORE THAN 0.0 M
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 17) # SNOW DEPTH MORE THAN 0.01 M   
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 18) # SNOW DEPTH MORE THAN 0.10 M
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 19) # SNOW DEPTH MORE THAN 0.50 M
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 20) # HORIZONTAL VISIBILITY LESS THAN 50 M
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 21) # HORIZONTAL VISIBILITY LESS THAN 100 M
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 22) # HORIZONTAL VISIBILITY LESS THAN 1000 M
            cpt["condition_days_nbr_follows"] += 1

            if 'days_nbr_beyond_thresholds' in infos_dict:
                if "wind_speed_10" in infos_dict["days_nbr_beyond_thresholds"]["wind_speed_equalORmore"]:

                    wind_speed_10 = infos_dict["days_nbr_beyond_thresholds"]["wind_speed_equalORmore"]["wind_speed_10"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), wind_speed_10) 
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    wind_speed_20 = infos_dict["days_nbr_beyond_thresholds"]["wind_speed_equalORmore"]["wind_speed_20"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), wind_speed_20)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    wind_speed_30 = infos_dict["days_nbr_beyond_thresholds"]["wind_speed_equalORmore"]["wind_speed_30"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), wind_speed_30)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "max_temp_negative" in infos_dict["days_nbr_beyond_thresholds"]["negative_temperature"]:
                    max_temp_negative = infos_dict["days_nbr_beyond_thresholds"]["negative_temperature"]["max_temp_negative"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), max_temp_negative)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1   
                
                if "max_temp_25" in infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]:

                    max_temp_25 = infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]["max_temp_25"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), max_temp_25)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    max_temp_30 = infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]["max_temp_30"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), max_temp_30)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)            
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "max_temp_35" in infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]:
                    max_temp_35 = infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]["max_temp_35"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), max_temp_35)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    max_temp_40 = infos_dict["days_nbr_beyond_thresholds"]["max_temp_equalORmore"]["max_temp_40"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), max_temp_40)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)                
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "max_temp_negative" in infos_dict["days_nbr_beyond_thresholds"]["negative_temperature"]:

                    min_temp_negative = infos_dict["days_nbr_beyond_thresholds"]["negative_temperature"]["min_temp_negative"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), min_temp_negative)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                
                if "snow_0" in infos_dict["days_nbr_beyond_thresholds"]["snow_more"]:
                    snow_0 = infos_dict["days_nbr_beyond_thresholds"]["snow_more"]["snow_0"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), snow_0)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    
                    snow_1 = infos_dict["days_nbr_beyond_thresholds"]["snow_more"]["snow_1"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), snow_1)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE) 
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "snow_10" in infos_dict["days_nbr_beyond_thresholds"]["snow_more"]:    
                    snow_10 = infos_dict["days_nbr_beyond_thresholds"]["snow_more"]["snow_10"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), snow_10)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    snow_50 = infos_dict["days_nbr_beyond_thresholds"]["snow_more"]["snow_50"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), snow_50)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE) 
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "visibility_50" in infos_dict["days_nbr_beyond_thresholds"]["visibility_less"]:

                    visibility_50 = infos_dict["days_nbr_beyond_thresholds"]["visibility_less"]["visibility_50"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"] ), visibility_50)                     
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    
                    visibility_100 = infos_dict["days_nbr_beyond_thresholds"]["visibility_less"]["visibility_100"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"] ), visibility_100)  
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    visibility_1000 = infos_dict["days_nbr_beyond_thresholds"]["visibility_less"]["visibility_1000"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), visibility_1000)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE) 
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    
            else:
                for k in range(15):
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1

            ####################################################################################################################################
            '''section 4: extreme values section'''

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 23) # HAIL
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 24) # THUNDERSTORM
            cpt["condition_days_nbr_follows"] += 1
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["temperatureSensorheightGMSL"]) # temperature
            except:
                pass
            cpt['height_of_sensor'] += 1            
            
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), CODES_MISSING_LONG)
            cpt["first_order_statistics"] += 1
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["windSensorheightGMSL"]) # wind 
            except:
                pass
            cpt["height_of_sensor"] += 1
            
            codes_set(ibufr, '#{0}#instrumentationForWindMeasurement'.format(rank), station_data["instrumentationForWindMeasurement"]) #Flag table for element 002002

            codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
            codes_set(ibufr, '#{0}#day'.format(cpt["day"]), 1)
            codes_set(ibufr, '#{0}#hour'.format(cpt["hour"]), 6) # why 6? la precipitation n'est envoye que dans les SYNOP de 6:00?
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), days_nbr) #why days_nbr?  #unit == day
            cpt["occurence_qualifier"] += 1
            cpt["day"] += 1
            cpt["hour"] += 1
            cpt["timePeriod"] += 1
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["precipitationSensorheightGMSL"]) # precipitation
            except:
                pass
            cpt["height_of_sensor"] += 1  
 
 
            if "extreme_values" in infos_dict:
                if "group6" in infos_dict["extreme_values"]:

                    hail = infos_dict["extreme_values"]["group6"]["hail"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), hail)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    thunderstorm = infos_dict["extreme_values"]["group6"]["thunderstorm"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), thunderstorm)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "group0" in infos_dict["extreme_values"]:
                    highest_daily_mean_temperature = infos_dict["extreme_values"]["group0"]["highest_daily_mean_temperature"]
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group0"]["occurence"])
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group0"]["day"])
                    codes_set(ibufr, '#{0}#highestDailyMeanTemperature'.format(rank), highest_daily_mean_temperature)
                    cpt["occurence_qualifier"] += 1
                    cpt["day"] += 1
                else:
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#highestDailyMeanTemperature'.format(rank), CODES_MISSING_LONG)
                    cpt["occurence_qualifier"] += 1
                    cpt["day"] += 1            
            
                if "group1" in infos_dict["extreme_values"]:
                    lowest_daily_mean_temperature = infos_dict["extreme_values"]["group1"]["lowest_daily_mean_temperature"]
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group1"]["occurence"])
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group1"]["day"])   
                    codes_set(ibufr, '#{0}#lowestDailyMeanTemperature'.format(rank), lowest_daily_mean_temperature)
                    cpt["occurence_qualifier"] += 1
                    cpt["day"] += 1
                else:
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#lowestDailyMeanTemperature'.format(rank), CODES_MISSING_LONG)
                    cpt["occurence_qualifier"] += 1
                    cpt["day"] += 1            

                if "group2" in infos_dict["extreme_values"]:
                    highest_temperature = infos_dict["extreme_values"]["group2"]["highest_temperature"]
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group2"]["occurence"])
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group2"]["day"])
                    codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 2) # 2: max value
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), highest_temperature)
                else:
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)                
                    codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 2) # 2: max value
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_LONG)

                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1
                cpt["first_order_statistics"] += 1
                cpt["air_temp"] += 1     


                if "group3" in infos_dict["extreme_values"]:
                    lowest_temperature = infos_dict["extreme_values"]["group3"]["lowest_temperature"]
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group3"]["occurence"])
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group3"]["day"])
                    codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 3) # 3: min value
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), lowest_temperature)

                else:
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)                
                    codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 3)             
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_LONG)

                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1
                cpt["first_order_statistics"] += 1
                cpt["air_temp"] += 1                

                if "group5" in infos_dict["extreme_values"]:
                    highest_gust_wind_speed = infos_dict["extreme_values"]["group5"]["highest_gust_wind_speed"]# the highest_gust_wind_speed unit should be MPS
                    if infos_dict["extreme_values"]["group5"]["unit"] == "KT":
                        highest_gust_wind_speed /=  1.944
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group5"]["occurence"])
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group5"]["day"])
                    codes_set(ibufr, '#{0}#maximumInstantaneousWindSpeed'.format(rank), int(highest_gust_wind_speed))

                else:
                    codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#maximumInstantaneousWindSpeed'.format(rank), CODES_MISSING_LONG)

                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1    

            else:
                for k in range(1):
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#highestDailyMeanTemperature'.format(rank), CODES_MISSING_LONG)
                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1

                codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#lowestDailyMeanTemperature'.format(rank), CODES_MISSING_LONG)
                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1            

                codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)                
                codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 2) # 2: max value
                codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_LONG)
                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1
                cpt["first_order_statistics"] += 1
                cpt["air_temp"] += 1  

                codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)                
                codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 3)             
                codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_LONG)
                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1
                cpt["first_order_statistics"] += 1
                cpt["air_temp"] += 1 
                    
                codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#day'.format(cpt["day"]),CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#maximumInstantaneousWindSpeed'.format(rank), CODES_MISSING_LONG)
                cpt["occurence_qualifier"] += 1
                cpt["day"] += 1

            #################################################################################################
            
            if "monthly_data_section" in infos_dict:
                if "group6" in infos_dict["monthly_data_section"]:
                    total_precipitation = infos_dict["monthly_data_section"]["group6"]["total_precipitation"]
                    Frequency_group = infos_dict["monthly_data_section"]["group6"]["Frequency_group"] 
                    days_number_more_1mm = infos_dict["monthly_data_section"]["group6"]["days_number_more_1mm"]
                    codes_set(ibufr, '#{0}#totalAccumulatedPrecipitation'.format(2 * rank -1 ), total_precipitation)

                    if Frequency_group == "/":
                        codes_set(ibufr, '#{0}#frequencyGroupPrecipitation'.format(rank), CODES_MISSING_LONG)
                    else:
                        codes_set(ibufr, '#{0}#frequencyGroupPrecipitation'.format(rank), int(Frequency_group))
                    codes_set(ibufr, '#{0}#numberOfDaysWithPrecipitationEqualToOrMoreThan1Mm'.format(2 * rank -1), days_number_more_1mm)
                else:
                    codes_set(ibufr, '#{0}#totalAccumulatedPrecipitation'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                    codes_set(ibufr, '#{0}#frequencyGroupPrecipitation'.format(rank), CODES_MISSING_LONG)
                    codes_set(ibufr, '#{0}#numberOfDaysWithPrecipitationEqualToOrMoreThan1Mm'.format(2 * rank -1), CODES_MISSING_LONG)
            else:
                codes_set(ibufr, '#{0}#totalAccumulatedPrecipitation'.format(2 * rank -1), CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#{0}#frequencyGroupPrecipitation'.format(rank), CODES_MISSING_LONG)
                codes_set(ibufr, '#{0}#numberOfDaysWithPrecipitationEqualToOrMoreThan1Mm'.format(2 * rank -1), CODES_MISSING_LONG)                
            

            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 10) # PRECIPITATION EQUAL TO OR MORE THAN 1.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 11) # PRECIPITATION EQUAL TO OR MORE THAN 5.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 12) # PRECIPITATION EQUAL TO OR MORE THAN 10.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 13) # PRECIPITATION EQUAL TO OR MORE THAN 50.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1  
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 14) # PRECIPITATION EQUAL TO OR MORE THAN 100.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1
            
            codes_set(ibufr, '#{0}#conditionForWhichNumberOfDaysOfOccurrenceFollows'.format(cpt['condition_days_nbr_follows']), 15) # PRECIPITATION EQUAL TO OR MORE THAN 150.0 KG/M**2
            cpt["condition_days_nbr_follows"] += 1
            
            if "days_nbr_beyond_thresholds" in infos_dict:
                if "precipitation_1"  in infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]:

                    precipitation_1 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_1"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), precipitation_1)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    precipitation_5 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_5"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), precipitation_5)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)          
                    cpt["total_nbr_respect_accumulation_average"] += 1

                if "precipitation_10"  in infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]:    

                    precipitation_10 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_10"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), precipitation_10)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    precipitation_50 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_50"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"] ), precipitation_50)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE) 
                    cpt["total_nbr_respect_accumulation_average"] += 1 

                if "precipitation_100"  in infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]:
                    precipitation_100 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_100"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), precipitation_100)
                    cpt["total_nbr_respect_accumulation_average"] += 1

                    precipitation_150 = infos_dict["days_nbr_beyond_thresholds"]["precipitation_equalORmore"]["precipitation_150"]
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt["total_nbr_respect_accumulation_average"]), precipitation_150)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                else:
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)
                    cpt["total_nbr_respect_accumulation_average"] += 1
                    codes_set(ibufr, '#{0}#totalNumberWithRespectToAccumulationOrAverage'.format(cpt['total_nbr_respect_accumulation_average']), CODES_MISSING_DOUBLE)             
                    cpt["total_nbr_respect_accumulation_average"] += 1                
            
            else:
                pass
            
            
            if "extreme_values" in infos_dict:
                if "group4" in infos_dict["extreme_values"]:
                    highest_daily_precipitation = infos_dict["extreme_values"]["group4"]["highest_daily_precipitation"]
                    if highest_daily_precipitation == '////':
                        codes_set(ibufr, '#{0}#highestDailyAmountOfPrecipitation'.format(rank), CODES_MISSING_DOUBLE)

                    elif highest_daily_precipitation == '9999': # trace denotes an amount of precipitation, such as rain or snow, that is greater than zero, but is too small to be measured by standard units or methods of measurement
                        codes_set(ibufr, '#{0}#highestDailyAmountOfPrecipitation'.format(rank), 0)
                    else:
                        codes_set(ibufr, '#{0}#dayOfOccurrenceQualifier'.format(cpt['occurence_qualifier']), infos_dict["extreme_values"]["group4"]["occurence"])
                        codes_set(ibufr, '#{0}#day'.format(cpt["day"]), infos_dict["extreme_values"]["group4"]["day"])
                        codes_set(ibufr, '#{0}#highestDailyAmountOfPrecipitation'.format(rank), highest_daily_precipitation)
                        cpt["occurence_qualifier"] += 1
                        cpt["day"] += 1


            ###################################################################################
            codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), CODES_MISSING_DOUBLE)
            cpt["height_of_sensor"] += 1

            '''section 2: normal data''' 
            
            if "monthly_normals" in infos_dict:
                if "group0" in infos_dict["monthly_normals"]:
                    reference_period_begin = infos_dict["monthly_normals"]["reference_period_begin"]
                    reference_period_end = infos_dict["monthly_normals"]["reference_period_end"]
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), int(reference_period_begin))
                    cpt["year"] += 1
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), int(reference_period_end))
                    cpt["year"] += 1
                else:
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), CODES_MISSING_DOUBLE)
                    cpt["year"] += 1
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), CODES_MISSING_DOUBLE)
                    cpt["year"] += 1      

            codes_set(ibufr, '#{0}#month'.format(cpt["month"]), infos_dict["identification_section"]["month"])
            codes_set(ibufr, '#{0}#day'.format(cpt["day"]), 1)
            codes_set(ibufr, '#{0}#hour'.format(cpt["hour"]), 0)
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), 0) # 0 hour
            cpt["timePeriod"] += 1 
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), 1) # 1 month
            cpt["month"] += 1 
            cpt["day"] += 1 
            cpt["hour"] += 1 
            cpt["timePeriod"] += 1 

            ###################################################################################
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 4) # mean values
            cpt["first_order_statistics"] += 1 

            codes_set(ibufr, '#{0}#pressureReducedToMeanSeaLevel'.format(2 * rank), CODES_MISSING_DOUBLE) 
            codes_set(ibufr, '#{0}#nonCoordinateGeopotentialHeight'.format(2 * rank), CODES_MISSING_DOUBLE)            
            codes_set(ibufr, '#{0}#pressure'.format(2 * rank), CODES_MISSING_DOUBLE) # todo
            codes_set(ibufr, '#{0}#nonCoordinatePressure'.format(2 * rank), CODES_MISSING_DOUBLE)
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["temperatureSensorheightGMSL"]) #temperature
            except:
                pass
            cpt["height_of_sensor"] += 1 

            codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), CODES_MISSING_DOUBLE)
            cpt["air_temp"] += 1 
            codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank), CODES_MISSING_DOUBLE)

            codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank ), CODES_MISSING_DOUBLE) 
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format( 2 * rank), CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank), CODES_MISSING_DOUBLE) 
            codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#{0}#vapourPressure'.format(2*rank), CODES_MISSING_LONG)

            if "monthly_normals" in infos_dict:
                if "group1" in infos_dict["monthly_normals"]:
                    pressure_station_level = infos_dict["monthly_normals"]["group1"]["pressure_station_level"] 
                    codes_set(ibufr, '#{0}#nonCoordinatePressure'.format(2 * rank), pressure_station_level) # unit == Pa


                if "group2" in infos_dict["monthly_normals"]:
                    if "pressure_sea_level" in infos_dict["monthly_normals"]["group2"]:
                        codes_set(ibufr, '#{0}#pressureReducedToMeanSeaLevel'.format(2 * rank), infos_dict["monthly_normals"]["group2"]["pressure_sea_level"])

                    elif "geopotential" in infos_dict["monthly_normals"]["group2"]:
                        codes_set(ibufr, '#{0}#nonCoordinateGeopotentialHeight'.format(2 * rank), infos_dict["monthly_normals"]["group2"]["geopotential"]) # todo

                if "group3" in infos_dict["monthly_normals"]:
                    air_temperature_value = infos_dict["monthly_normals"]["group3"]["air_temperature_value"]
                    deviation_value = infos_dict["monthly_normals"]["group3"]["deviation_value"]
                    codes_set(ibufr, '#{0}#airTemperature'.format(cpt['air_temp']), air_temperature_value)
                    cpt["air_temp"] += 1 

                    if deviation_value != "///":
                        codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format(2 * rank), deviation_value)
                    else:
                        codes_set(ibufr, '#{0}#dailyMeanTemperatureStandardDeviation'.format( 2 * rank), CODES_MISSING_DOUBLE)
          

                if "group4" in infos_dict["monthly_normals"]:

                    MAX_daily_temperature_value = infos_dict["monthly_normals"]["group4"]["MAX_daily_temperature_value"]
                    MIN_daily_temperature_value = infos_dict["monthly_normals"]["group4"]["MIN_daily_temperature_value"]
                    if MAX_daily_temperature_value != "///":
                        codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), MAX_daily_temperature_value)
                    else:
                        codes_set(ibufr, '#{0}#maximumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), CODES_MISSING_DOUBLE)

                    if MIN_daily_temperature_value != "///":
                        codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), MIN_daily_temperature_value)
                    else:
                        codes_set(ibufr, '#{0}#minimumTemperatureAtHeightSpecifiedPast24Hours'.format(2*rank), CODES_MISSING_DOUBLE)
           
                if "group5" in infos_dict["monthly_normals"]:
                    vapour_pressure = infos_dict["monthly_normals"]["group5"]["vapour_pressure"]
                    codes_set(ibufr, '#{0}#vapourPressure'.format(2*rank), vapour_pressure)

            
            codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank ), CODES_MISSING_LONG) 
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format( 2 * rank), CODES_MISSING_LONG)
            codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank), CODES_MISSING_LONG)  
            
            if "extreme_values" in infos_dict:
                
                codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank ), 15) 
                codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format( 2 * rank), 18)
                codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2 * rank), 6)  
                
                if "group7" in infos_dict["extreme_values"]: # check the last group of the last section

                    max_extreme_temp_time = infos_dict["extreme_values"]["group7"]["max_extreme_temp_time"]
                    min_extreme_temp_time = infos_dict["extreme_values"]["group7"]["min_extreme_temp_time"] 
                    reading_type  = infos_dict["extreme_values"]["group7"]["reading_type"] 
                    if max_extreme_temp_time != "//":
                        codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMaximumTemperature'.format(2*rank), int(max_extreme_temp_time))
                    
                    if min_extreme_temp_time != "//":
                        codes_set(ibufr, '#{0}#principalTimeOfDailyReadingOfMinimumTemperature'.format(2*rank), int(min_extreme_temp_time)) 

                    if reading_type != "/": 
                        codes_set(ibufr, '#{0}#indicatorToSpecifyObservingMethodForExtremeTemperatures'.format(2 * rank), int(reading_type))  



            ###################################################################################    
            codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), CODES_MISSING_DOUBLE) #total sunshine?
            cpt['height_of_sensor'] += 1
            codes_set(ibufr, '#{0}#totalSunshine'.format(3*rank), CODES_MISSING_LONG)
            if "monthly_normals" in infos_dict:
                if "group7" in infos_dict["monthly_normals"]:
                    total_sunshine = infos_dict["monthly_normals"]["group7"]["total_sunshine"]
                    codes_set(ibufr, '#{0}#totalSunshine'.format(3*rank), total_sunshine)
                


            ###################################################################################
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), CODES_MISSING_LONG)
            cpt["first_order_statistics"] += 1

            codes_set(ibufr, '#{0}#year'.format(cpt["year"]), CODES_MISSING_LONG)
            cpt["year"] += 1 
            codes_set(ibufr, '#{0}#year'.format(cpt["year"]), CODES_MISSING_LONG)
            cpt["year"] += 1 

            if "monthly_normals" in infos_dict:
                if "group0" in infos_dict["monthly_normals"]:
                    reference_period_begin = infos_dict["monthly_normals"]["reference_period_begin"]
                    reference_period_end = infos_dict["monthly_normals"]["reference_period_end"]
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), int(reference_period_begin))
                    cpt["year"] += 1
                    codes_set(ibufr, '#{0}#year'.format(cpt["year"]), int(reference_period_end))
                    cpt["year"] += 1


            codes_set(ibufr, '#{0}#month'.format(cpt["month"]), infos_dict["identification_section"]["month"])
            codes_set(ibufr, '#{0}#day'.format(cpt["day"]), 1)
            codes_set(ibufr, '#{0}#hour'.format(cpt["hour"]), 6) # 6 ?
            codes_set(ibufr, '#{0}#timePeriod'.format(cpt["timePeriod"]), 1)  #unit == month
            cpt["month"] += 1 
            cpt["day"] += 1 
            cpt["hour"] += 1 
            cpt["timePeriod"] += 1 
            



            ###################################################################################
            try:
                codes_set(ibufr, '#{0}#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform'.format(cpt['height_of_sensor']), station_data["precipitationSensorheightGMSL"]) # precipitation
            except:
                pass
            cpt["height_of_sensor"] += 1 
            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), 4) # mean value
            cpt["first_order_statistics"] += 1 

            codes_set(ibufr, '#{0}#totalAccumulatedPrecipitation'.format(2 * rank), CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#{0}#numberOfDaysWithPrecipitationEqualToOrMoreThan1Mm'.format(2*rank), CODES_MISSING_LONG)            

            codes_set(ibufr, '#{0}#firstOrderStatistics'.format(cpt["first_order_statistics"]), CODES_MISSING_LONG) 
            cpt["first_order_statistics"] += 1 

            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 1) # PRESSURE 
            cpt["nbr_missing_values"] += 1 
            
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 2) # TEMPERATURE
            cpt["nbr_missing_values"] += 1 
            
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 3) # extreme TEMPERATURE             
            cpt["nbr_missing_values"] += 1

            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1

            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 4) # VAPOUR PRESSURE
            cpt["nbr_missing_values"] += 1 
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 5)  # PRECIPITATION 
            cpt["nbr_missing_values"] += 1 
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 6) # SUNSHINE DURATION
            cpt["nbr_missing_values"] += 1 
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] +=  1
            
            if "monthly_normals" in infos_dict:
                
                if "group6" in infos_dict["monthly_normals"]:
                    total_precipitation = infos_dict["monthly_normals"]["group6"]["total_precipitation"]
                    days_number_more_1mm = infos_dict["monthly_normals"]["group6"]["days_number_more_1mm"]
                    codes_set(ibufr, '#{0}#totalAccumulatedPrecipitation'.format(2 * rank), total_precipitation)
                    codes_set(ibufr, '#{0}#numberOfDaysWithPrecipitationEqualToOrMoreThan1Mm'.format(2*rank), days_number_more_1mm)

                if "missing_years_group8" in infos_dict["monthly_normals"]:

                    pressure = infos_dict["monthly_normals"]["missing_years_group8"]["pressure"]
                    if pressure == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else: 
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), pressure)
                    cpt['nbr_missing_entities'] +=  1 

                    air_temperature = infos_dict["monthly_normals"]["missing_years_group8"]["air_temperature"]
                    if air_temperature == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else:                     
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), air_temperature)
                    cpt['nbr_missing_entities'] += 1 

                    extreme_air_temperature = infos_dict["monthly_normals"]["missing_years_group8"]["extreme_air_temperature"] 
                    if extreme_air_temperature == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else: 
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), extreme_air_temperature)
                    cpt['nbr_missing_entities'] +=  1
        

                if "missing_years_group9" in infos_dict["monthly_normals"]:

                    vapour_pressure = infos_dict["monthly_normals"]["missing_years_group9"]["vapour_pressure"]
                    if vapour_pressure == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), vapour_pressure)
                    cpt['nbr_missing_entities'] += 1
                    
                    precipitation = infos_dict["monthly_normals"]["missing_years_group9"]["precipitation"]
                    if precipitation == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else:                    
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), precipitation)
                    cpt['nbr_missing_entities'] += 1
                    
                    sunshine_duration = infos_dict["monthly_normals"]["missing_years_group9"]["sunshine_duration"]
                    if sunshine_duration == 0:
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
                    else:                     
                        codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), sunshine_duration)
                    cpt['nbr_missing_entities'] += 1


            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 7)
            cpt['nbr_missing_values'] += 1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] += 1
            codes_set(ibufr, '#{0}#qualifierForNumberOfMissingValuesInCalculationOfStatistic'.format(cpt['nbr_missing_values']), 8)
            cpt['nbr_missing_values'] += 1
            codes_set(ibufr, '#{0}#totalNumberOfMissingEntitiesWithRespectToAccumulationOrAverage'.format(cpt['nbr_missing_entities']), CODES_MISSING_LONG)
            cpt['nbr_missing_entities'] += 1

    # Encode the keys back in the data section
    codes_set(ibufr, 'pack', 1)

    # result_file = open(file_path + '.bufr', 'wb')
    result_file = open(file_path , 'wb')
    result_file.write(header_compilation.encode("ISO-8859-1") + b"\r\r\n")
    codes_write(ibufr, result_file) # write the message to output
    
    codes_release(ibufr) # delete handle
    #print ("Created output BUFR file ")


def decode_tac_to_bufr(encoded_messages, typicalYear, typicalMonth, file_path, header_compilation):
    try:
        bufr_encode(encoded_messages, typicalYear, typicalMonth, file_path, header_compilation)
    except Exception as e:
        outfile = open(file_path, 'wb')
        outfile.write(header_compilation.encode("ISO-8859-1") + b"\r\r\n")
        outfile.write(b'NIL=')
        outfile.close()
        print(e)


