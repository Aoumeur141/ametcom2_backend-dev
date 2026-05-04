import re
from datetime import datetime
import pandas as pd

# Récupération des stations
Stations_data = pd.read_csv('climat_codes/station.csv',sep=';')
# Information à compléter par les trnsmissions
station_altitude = 195

#Expression régulière des sections
section0 = r'CLIMAT ([0-9]{5}) ([0-9]{5}) ' #CLIMAT MMJJJ IIiii
section1 = r'111( 1[0-9\/]{4})?( 2[0-9\/]{4})?( 3[01\/][0-9\/]{6})?( 4[01\/][0-9\/]{3}[01\/][0-9\/]{3})?( 5[0-9\/]{3})?( 6[0-9\/]{4}[0-6\/][0-9\/]{2})?( 7[0-9\/]{6})?( 8[0-9]{6})( 9[0-9]{6})' 
#111	 1P0P0P0P0	 2PPPP	 3snTTTststst	 4snTxTxTxsnTnTnTn
#5eee	 6R1R1R1R1Rdnrnr	 7S1S1S1pSpSpS	 8mPmPmTmTmTxmTn
#9mememRmRmSmS

# 0YbYbYcYc	 1P0P0P0P0	 2PPPP	 3snTTTststst	 4snTxTxTxsnTnTnTn 5eee	 6R1R1R1R1nrnr	 7S1S1S1	 8yPyPyTyTyTxyTx	 9yeyeyRyRySyS)
section2 = r'( 222( 0[0-9\/]{4})?( 1[0-9\/]{4})?( 2[0-9\/]{4})?( 3[01\/][0-9\/]{6})?( 4[01\/][0-9\/]{3}[01\/][0-9\/]{3})?( 5[0-9\/]{3})?( 6[0-9\/]{6})?( 7[0-9\/]{3})?( 8[0-9\/]{6})( 9[0-9\/]{6}))?' 

section3 = r'( 333( 0[0-9\/]{4})?( 1[0-9\/]{4})?( 2[0-9\/]{4})?( 3[0-9\/]{4})?( 4[0-9\/]{4})?( 5[0-9\/]{4})?( 6[0-9\/]{4})?( 7[0-9\/]{4})?( 8[0-9\/]{6})?( 9[0-9\/]{6})?)?' 
#  0T25T25T30T30	 1T35T35T40T40	 2Tn0Tn0Tx0Tx0	 3R01R01R05R05  4R10R10R50R50	 5R100R100R150R150	 6s00s00s01s01	 7s10s10s50s50  8f10f10f20f20f30f30	 9V1V1V2V2V3V3)

section4 = r'( 444( 0[01\/][0-9\/]{5})?( 1[01\/][0-9\/]{5})?( 2[01\/][0-9\/]{5})?( 3[01\/][0-9\/]{5})?( 4[0-9\/]{6})?( 5[0-9\/]{6})?( 6[0-9\/]{4})?( 7[0-9\/]{5})?)?' 
# 0snTxdTxdTxdyxyx	 1snTndTndTndynyn	 2snTaxTaxTaxyaxyax 3snTanTanTanyanyan	 4RxRxRxRxyryr	 5iwfxfxfxyfxyfx 6DtsDtsDgrDgr	 7iyGxGxGnGn)

section5 = r'( 555( 0[0-9\/]{6})?( 1[0-9\/]{6})?( 2[0-9\/]{6})?)?'
section6 = r'( 666 [0-9/\s]+)?'
CLIMAT_pattern = section0 + r'((NIL)|(' + section1 + section2 +\
                        section3 + section4 + section5 +  r'))='

def compute_temperature(temp_sign, temperature):
    """
    Conversion des températures
    """
    if temp_sign == 0:
        pass
    elif temp_sign == 1:
        temperature *= -1
    elif temp_sign == 9:
        pass # Relative humidity follows

    return temperature  / 10

def decode_groups_1_to_6(section, pressure_station_level, pressure_sea_level, temperature, minMAX_temperature, vapour_pressure, total_precipitation):
    """
    Fonction non utilisée
    """
    section_dict = {}
    # Monthly mean pressure at station level
    if pressure_station_level:
        if pressure_station_level[2] == "0":
            value = "1" + pressure_station_level[2:]
        else:
            value = pressure_station_level[2:]
        section_dict["group1"] = {"pressure_station_level":  int(value) * 10, "unit": "Pa"} 



    # Monthly mean pressure omitting the thousands digit or monthly mean geopotential for surface stations
    if pressure_sea_level:
        if station_altitude <= 500: # geopotential condition  
            if pressure_sea_level[2] == "0":
                value = "1" + pressure_sea_level[2:]
            else:
                value = pressure_sea_level[2:] 
            
            value = int(value) * 10 
            section_dict["group2"] =  {"pressure_sea_level":  value, "unit": "Pa"} 
        else: # "station en altitude" case
            # todo: "si la surface isobar de ref pour le calcul des geopotentiels = 850 hpa ==> premier chiffre est 1"
            value = int(pressure_sea_level[2:]) 
            section_dict["group2"] =  {"geopotential":  value, "unit": "gpm"} 


    # Monthly mean air temperature & Standard deviation of daily mean values relative to the monthly mean air temperature
    if temperature and '/' not in temperature:
        section_dict["group3"] = {}
        air_temperature_value = compute_temperature(int(temperature[2]), int(temperature[3:6]))
        section_dict["group3"]["air_temperature_value"] = air_temperature_value + 273.15

        if temperature[6:9] != "///":
            deviation_value = compute_temperature(0 , int(temperature[6:9]))  #always positive ?
            section_dict["group3"]["deviation_value"] = deviation_value 
        else:
            section_dict["group3"]["deviation_value"] = "///"
        section_dict["group3"]["unit"] =  "K"

    # Mean daily min/MAX air temperature of the month
    if minMAX_temperature:

        section_dict["group4"] = {}

        if minMAX_temperature[3:6] != "///":
            MAX_temperature_value = compute_temperature(int(minMAX_temperature[2]), int(minMAX_temperature[3:6]))
            section_dict["group4"]["MAX_daily_temperature_value"] = MAX_temperature_value + 273.15
        else:
            section_dict["group4"]["MAX_daily_temperature_value"] = "///"

        if minMAX_temperature[7:10] != "///":
            MIN_temperature_value = compute_temperature(int(minMAX_temperature[6]), int(minMAX_temperature[7:10])) 
            section_dict["group4"]["MIN_daily_temperature_value"] = MIN_temperature_value + 273.15
        else:
            section_dict["group4"]["MIN_daily_temperature_value"] = "///"

        section_dict["group4"]["unit"] =  "K"
    
    # Mean vapour pressure for the month
    if vapour_pressure and '/' not in vapour_pressure:
        section_dict["group5"] = {"vapour_pressure":  int(vapour_pressure[2:]) * 10, "unit": "Pa"}  

    # Total precipitation for the month.
    if total_precipitation and '/' not in total_precipitation:
        section_dict["group6"] = {}
        section_dict["group6"]["total_precipitation"] = int(total_precipitation[2:6]) # values [8899, 9999] not included. CODE 9999 == More than zero and less than 1 mm
        section_dict["group6"]["unit"] = "mm"
        
        if section == 1:
            days_nbr = int(total_precipitation[7:9]) # Number of days in the month with precipitation equal to or greater than 1 millimetre.
            section_dict["group6"]["Frequency_group"] = total_precipitation[6] # code table 3534, Frequency_group can be= '/'
            section_dict["group6"]["days_number_more_1mm"] = days_nbr
        if section == 2:
            days_nbr = int(total_precipitation[6:8])
            section_dict["group6"]["days_number_more_1mm"] = days_nbr

    return section_dict

def get_ref_period(ref_year):

    years_thousands = datetime.utcnow().year // 100
    years_units = datetime.utcnow().year % 100

    if int(ref_year) <= years_units: # current century
        ref_year = years_thousands * 100 + int(ref_year)
    else:
        ref_year = (years_thousands - 1) * 100 + int(ref_year)
    return ref_year

def decode_section0(month_year, station):

    section0_dict = {}
    years_thousands = datetime.utcnow().year // 1000
    section0_dict["month"] = int(month_year[0:2])
    section0_dict["year"] = 1000 * years_thousands + int(month_year[2:5])
    section0_dict["station"] = station
    return section0_dict

def decode_CLIMAT(tac_array):

    infos_array = []
    for tac in tac_array:
        tac = " ".join(tac.split())
        infos = {} 
        matcher = re.match(CLIMAT_pattern , tac)        

        if matcher:
            nil_var = matcher.group(4) 
            
            if nil_var != 'NIL':

                # section 0 : identification
                infos["identification_section"] = decode_section0(matcher.group(1), matcher.group(2))

                # station_altitude = Stations_data.loc[Stations_data['station_id'] == int(matcher.group(2)),'ground_elevation'].values[0]
                
                # section 1: Monthly data

                section1_dict = decode_groups_1_to_6(1, matcher.group(6), matcher.group(7), matcher.group(8), matcher.group(9), matcher.group(10), matcher.group(11))
                
                # group7: Sunshine duration
                group7 = matcher.group(12)
                if group7 and '/' not in group7:
                    
                    section1_dict["group7"] = {}
                    section1_dict["group7"]["total_sunshine"] = int(group7[2:5]) if '/' not in group7[2:5] else 0 # Total sunshine for the month to the nearest hour
                    section1_dict["group7"]["unit"] = "hour"

                    total_sunshine_percent = group7[5:8] # Percentage of total sunshine duration relative to the normal.
                    if total_sunshine_percent == "999":
                        total_sunshine_percent = "0"
                    section1_dict["group7"]["total_sunshine_percent"] = total_sunshine_percent
                

                # group8: missing days
                group8 = matcher.group(13)
                if group8 and '/' not in group8: # always present
                    section1_dict["missing_days_group8"] = {}
                    section1_dict["missing_days_group8"]["pressure"] = int(group8[2:4])  # Number of days missing from the records for pressure.
                    section1_dict["missing_days_group8"]["air_temperature"] = int(group8[4:6])  # Number of days missing from the records for air temperature.
                    '''it concerns CLIMAT FM 71 - X
                     section1_dict["missing_days_group8"]["extreme_air_temperature"] = int(group8[6:8]) # Number of days missing from the record for extreme temp
                    '''
                    section1_dict["missing_days_group8"]["max_temperature"] = int(group8[6]) # Number of days missing from the record for daily maximum air temperature.
                    section1_dict["missing_days_group8"]["min_temperature"] = int(group8[7])
                    section1_dict["missing_days_group8"]["unit"] = "day"

                # group9: missing days
                group9 = matcher.group(14)
                if group9 and '/' not in group9: # always present
                    section1_dict["missing_days_group9"] = {}
                    section1_dict["missing_days_group9"]["vapour_pressure"] =  int(group9[2:4])  # Number of days missing from the records for vapour pressure.
                    section1_dict["missing_days_group9"]["precipitation"] = int(group9[4:6]) # Number of days missing from the records for precipitation.
                    section1_dict["missing_days_group9"]["sunshine_duration"] = int(group9[6:8]) # Number of days missing from the records for sunshine duration
                    section1_dict["missing_days_group9"]["unit"] = "day"

                infos["monthly_data_section"] = section1_dict

                # section 2:
                section2_dict = {}

                group0 = matcher.group(16)
                if group0:
                    section2_dict["group0"] = {}
                    section2_dict["group0"]["reference_period_begin"] = get_ref_period(group0[2:4])
                    section2_dict["group0"]["reference_period_end"] = get_ref_period(group0[4:6])


                result_dict = decode_groups_1_to_6(2, matcher.group(17), matcher.group(18), matcher.group(19), matcher.group(20), matcher.group(21), matcher.group(22))
                section2_dict = {**section2_dict, **result_dict}  # python > 3.5 

                group7 = matcher.group(23)
                if group7 and '/' not in group7:# Total sunshine for the month to the nearest hour.
                    section2_dict["group7"] = {"total_sunshine": int(group7[2:5]), "unit": "hour" }
                
                group8 = matcher.group(24)
                if group8 and '/' not in group8:
                    section2_dict["missing_years_group8"] = {}
                    section2_dict["missing_years_group8"]["pressure"]  =  int(group8[2:4]) # Number of missing years within the reference period from the calculation of pressure normal.
                    section2_dict["missing_years_group8"]["air_temperature"] =  int(group8[4:6]) #Number of missing years within the reference period from the calculation of normal for mean air temperature.
                    section2_dict["missing_years_group8"]["extreme_air_temperature"] = int(group8[6:8]) #Number of missing years within the reference period from the calculation of normal for mean extreme air temperature. 
                    section2_dict["missing_years_group8"]["unit"] = "year"
                    
                group9 = matcher.group(25)
                if group9 and '/' not in group9:
                    section2_dict["missing_years_group9"] = {}
                    section2_dict["missing_years_group9"]["vapour_pressure"] = int(group9[2:4]) # Number of missing years within the reference period from the calculation of vapour pressure normal.
                    section2_dict["missing_years_group9"]["precipitation"] =  int(group9[4:6]) # Number of missing years within the reference period from the calculation of normal for precipitation.
                    section2_dict["missing_years_group9"]["sunshine_duration"] =  int(group9[6:8]) # Number of missing years within the reference period from the calculation of normal for sunshine duration.        
                    section2_dict["missing_years_group9"]["unit"] = "years"

                infos["monthly_normals"] = section2_dict

                # section 3: Number of days in the month with parameters beyond certain thresholds during the month referred to in MMJJJ
                section3_dict = {}

                section3_dict["max_temp_equalORmore"] = {}
                section3_dict["negative_temperature"] = {}
                section3_dict["precipitation_equalORmore"] = {}
                section3_dict["snow_more"] = {}
                section3_dict["wind_speed_equalORmore"] = {}
                section3_dict["visibility_less"] = {}

                group0 = matcher.group(27)
                if group0 and '/' not in group0:
                    section3_dict["max_temp_equalORmore"]["max_temp_25"] = int(group0[2:4]) # Number of days in the month with maximum air temperature equal to or more than 25°C.
                    section3_dict["max_temp_equalORmore"]["max_temp_30"] = int(group0[4:6])
                else:
                    section3_dict["max_temp_equalORmore"]["max_temp_25"] = 0
                    section3_dict["max_temp_equalORmore"]["max_temp_30"] = 0 

                group1 = matcher.group(28)
                if group1 and '/' not in group1: 
                    section3_dict["max_temp_equalORmore"]["max_temp_35"] = int(group1[2:4])
                    section3_dict["max_temp_equalORmore"]["max_temp_40"] = int(group1[4:6])
                else:
                    section3_dict["max_temp_equalORmore"]["max_temp_35"] = 0
                    section3_dict["max_temp_equalORmore"]["max_temp_40"] = 0

                group2 = matcher.group(29)
                if group2 and '/' not in group2:
                    section3_dict["negative_temperature"]["min_temp_negative"] = int(group2[2:4]) #Number of days in the month with minimum air temperature less than 0°C.
                    section3_dict["negative_temperature"]["max_temp_negative"] = int(group2[4:6]) #Number of days in the month with maximum air temperature less than 0°C.
                else:
                    section3_dict["negative_temperature"]["min_temp_negative"] = 0
                    section3_dict["negative_temperature"]["max_temp_negative"] = 0

                group3 = matcher.group(30)
                if group3 and '/' not in group3:
                    section3_dict["precipitation_equalORmore"]["precipitation_1"] = int(group3[2:4]) # Number of days in the month with precipitation equal to or more than 1.0 mm
                    section3_dict["precipitation_equalORmore"]["precipitation_5"] = int(group3[4:6])
                else:
                    section3_dict["precipitation_equalORmore"]["precipitation_1"] = 0
                    section3_dict["precipitation_equalORmore"]["precipitation_5"] = 0

                group4 = matcher.group(31)
                if group4 and '/' not in group4:
                    section3_dict["precipitation_equalORmore"]["precipitation_10"] = int(group4[2:4])
                    section3_dict["precipitation_equalORmore"]["precipitation_50"] = int(group4[4:6])
                else:
                    section3_dict["precipitation_equalORmore"]["precipitation_10"] = 0
                    section3_dict["precipitation_equalORmore"]["precipitation_50"] = 0

                group5 =  matcher.group(32)
                if group5 and '/' not in group5:
                    section3_dict["precipitation_equalORmore"]["precipitation_100"] = int(group5[2:4])
                    section3_dict["precipitation_equalORmore"]["precipitation_150"] = int(group5[4:6])
                else:
                    section3_dict["precipitation_equalORmore"]["precipitation_100"] = 0
                    section3_dict["precipitation_equalORmore"]["precipitation_150"] = 0

                group6 = matcher.group(33)
                if group6 and '/' not in group6:
                    section3_dict["snow_more"]["snow_0"] = int(group6[2:4]) #Number of days in the month with snow depth more than 0 cm
                    section3_dict["snow_more"]["snow_1"] = int(group6[4:6]) 
                else:    
                    section3_dict["snow_more"]["snow_0"] = 0
                    section3_dict["snow_more"]["snow_1"] = 0

                group7 = matcher.group(34)
                if group7 and '/' not in group7:
                    section3_dict["snow_more"]["snow_10"] = int(group7[2:4])
                    section3_dict["snow_more"]["snow_50"] = int(group7[4:6])
                else:
                    section3_dict["snow_more"]["snow_10"] = 0
                    section3_dict["snow_more"]["snow_50"] = 0

                group8 = matcher.group(35)
                if group8 and '/' not in group8:
                    section3_dict["wind_speed_equalORmore"]["wind_speed_10"] = int(group8[2:4]) #Number of days in the month with observed or recorded wind speed equal to or more than 10 metres per second or 20 knots. 
                    section3_dict["wind_speed_equalORmore"]["wind_speed_20"] = int(group8[4:6]) # equal to or more than 20 metres per second or 40 knots. 
                    section3_dict["wind_speed_equalORmore"]["wind_speed_30"] = int(group8[6:8]) # equal to or more than 30 metres per second or 60 knots.
                else:
                    section3_dict["wind_speed_equalORmore"]["wind_speed_10"] = 0
                    section3_dict["wind_speed_equalORmore"]["wind_speed_20"] = 0
                    section3_dict["wind_speed_equalORmore"]["wind_speed_30"] = 0
                group9 = matcher.group(36) 
                if group9 and '/' not in group9:
                    section3_dict["visibility_less"]["visibility_50"] = int(group9[2:4]) #Number of days in the month with observed or recorded visibility less than 50 m, irrespective of the duration of the observational period
                    section3_dict["visibility_less"]["visibility_100"] = int(group9[4:6]) # visibility less than 100 m
                    section3_dict["visibility_less"]["visibility_1000"] = int(group9[6:8]) # visibility less than 1 000 m
                else:
                    section3_dict["visibility_less"]["visibility_50"] = 0
                    section3_dict["visibility_less"]["visibility_100"] = 0
                    section3_dict["visibility_less"]["visibility_1000"] = 0
                infos["days_nbr_beyond_thresholds"] = section3_dict   

                # section 4: extreme values

                section4_dict = {}

                group0 = matcher.group(38)
                if group0:
                    sign_value = group0[2]
                    temp_value = group0[3:6] #Highest daily mean air temperature of the month
                    day_value = int(group0[6:8]) #Day of highest daily mean air temperature during the month.
                    occurence = 0
                    if day_value > 50:
                        occurence = 1
                        day_value -= 50
                    highest_daily_mean_temperature = compute_temperature(int(sign_value), int(temp_value))
                    section4_dict["group0"] = {"highest_daily_mean_temperature": highest_daily_mean_temperature + 273.15, "day": day_value, "unit": "K", "occurence": occurence}

                group1 = matcher.group(39)
                if group1:
                    sign_value = group1[2]
                    temp_value = group1[3:6]
                    day_value = int(group1[6:8]) # lowest 
                    occurence = 0 
                    if day_value > 50:
                        day_value -= 50
                        occurence = 1
                    lowest_daily_mean_temperature = compute_temperature(int(sign_value), int(temp_value))
                    section4_dict["group1"]= {"lowest_daily_mean_temperature": lowest_daily_mean_temperature + 273.15, "day": day_value, "unit": "K", "occurence": occurence}


                group2 = matcher.group(40)
                if group2:
                    sign_value = group2[2]
                    temp_value = group2[3:6] # Highest air temperature of the month
                    day_value = int(group2[6:8])   
                    occurence = 0
                    if day_value > 50:
                        day_value -= 50
                        occurence = 1
                    highest_temperature = compute_temperature(int(sign_value), int(temp_value))
                    section4_dict["group2"]= {"highest_temperature": highest_temperature + 273.15, "day": day_value, "unit": "K", "occurence": occurence}


                group3 = matcher.group(41)
                if group3:
                    sign_value = group3[2]
                    temp_value = group3[3:6] # Lowest air temperature of the month
                    day_value= int(group3[6:8])   
                    occurence = 0
                    if day_value > 50:
                        day_value -= 50
                        occurence = 1
                    lowest_temperature = compute_temperature(int(sign_value), int(temp_value))
                    section4_dict["group3"]= {"lowest_temperature": lowest_temperature + 273.15, "day": day_value, "unit": "K", "occurence": occurence}
                
                group4 = matcher.group(42)
                if group4 and '/' not in group4:
                    highest_daily_precipitation = group4[2:6] #Highest daily amount of precipitation during the month
                    day_value = int(group4[6:8]) 
                    occurence = 0
                    if day_value > 50:
                        day_value -= 50
                        occurence = 1
                    if highest_daily_precipitation == "9999": #trace case or missing
                        section4_dict["group4"] = {"highest_daily_precipitation": highest_daily_precipitation, "day": day_value, "unit": "mm" , "occurence": occurence}
                    else:
                        section4_dict["group4"] = {"highest_daily_precipitation": int(highest_daily_precipitation)/10, "day": day_value, "unit": "mm" , "occurence": occurence}

                group5 = matcher.group(43)
                if group5 and '/' not in group5:
                    if group5[2] == "0" or group5[2] == "1": 
                        wind_speed_unit =  "MPS" #Indicator for source and units of wind speed
                    elif group5[2] == "3" or group5[2] == "4":
                        wind_speed_unit =  "KT"
                    else:
                        wind_speed_unit = ""
                    # also, we can get the source of information from group5[1] 

                    # Highest gust wind speed observed or recorded during the month, in tenths of units indicated by iw
                    day_value = int(group5[6:8])
                    occurence = 0
                    if day_value > 50:
                        day_value -= 50
                        occurence = 1
                    section4_dict["group5"] = {"highest_gust_wind_speed": int(group5[2:5]) / 10, "day": day_value, "unit": wind_speed_unit, "occurence": occurence}

                group6 = matcher.group(44)
                if group6 and '/' not in group6:
                    section4_dict["group6"] = {}
                    section4_dict["group6"]["thunderstorm"] = int(group6[2:4]) # Number of days in the month with thunderstorm(s)
                    section4_dict["group6"]["hail"] = int(group6[4:6]) # Number of days in the month with hail

                group7 = matcher.group(45) 
                if group7 and '/' not in group7:
                    section4_dict["group7"] = {}

                    section4_dict["group7"]["reading_type"] =  group7[2] # indicator to specify type of reading
                    section4_dict["group7"]["max_extreme_temp_time"] =  group7[3:5] # Principal time of daily reading in UTC (hours) of maximum extreme temperature.
                    section4_dict["group7"]["min_extreme_temp_time"] =  group7[5:7]
                        
                infos["extreme_values"] = section4_dict 

                ''' section 5 : national data 
                section5_dict = {}
                group0 = matcher.group(47)
                if group0:
                    section5_dict['group1'] = {}
                    section5_dict['group1']['sand_dust_mist'] = group0[2:4] # brume de sable
                    section5_dict['group1']['blowing_sand_dust'] = group0[4:6] # chasse sable
                    section5_dict['group1']['sand_dust_storm'] = group0[6:8] # tempete de sable

                group1 = matcher.group(48)
                if group1:
                    section5_dict['group2'] = {}
                    section5_dict['group2']['fog'] = group0[2:4] # brouillard
                    section5_dict['group2']['frost'] = group0[4:6] # gelee
                    section5_dict['group2']['sirocco'] = group0[6:8] # sirocco

                group2 = matcher.group(49)
                if group2:
                    section5_dict['group3'] = {}
                    section5_dict['group3']['total_evaporation'] = group0[2:5]
                    section5_dict['group3']['mean_wind_speed'] = group0[5:8]
                infos['national_data'] = section5_dict '''

            else:    
                infos["identification_section"] = decode_section0(matcher.group(1), matcher.group(2))
                infos['NIL_content'] = ''
            infos_array.append({'content': tac, 'codes':infos})
        else:
            infos_array.append({'content': tac, 'codes':None})  #'erreur syntaxique'

    return infos_array
