import traceback
import sys
from eccodes import *
import pandas as pd
import metpy.calc
from metpy.units import units
import numpy as np
from .utils import *



def getStationInformationFromDB (stationID) :
    from station.models import Station
    try :
        station = Station.objects.get(code_omm = stationID)
        infos = {
            "stationID" : station.code_omm,
            "stationName" : station.nom,
            "stationType" : 1,
            "latitude" : station.latitude,
            "longitude" : station.longitude,
            "stationheightGMSL" : station.altitude ,
            "barometerheightGMSL" : station.elevation_barometre, 
            "precipitationSensorheightGMSL" : station.precipitation_sensor_elevation,
            "temperatureSensorheightGMSL" : station.temperature_sensor_elevation,
            "windSensorheightGMSL" : station.wind_sensor_elevation,
            "visibilitySensorheightGMSL" : station.visibility_sensor_elevation ,
            "wigosIdentifierSeries" : 0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : station.code_omm,
            "instrumentationForWindMeasurement" : 8,
            "observingMethodForExtremeTemperatures": 1
        }
        return infos
    except :
        infos = {
            "stationID" : stationID,
            "stationName" : "",
            "stationType" : 1,
            "latitude" : 0,
            "longitude" : 0,
            "stationheightGMSL" : 0,
            "barometerheightGMSL" : 0,
            "precipitationSensorheightGMSL" : 2,
            "temperatureSensorheightGMSL" : 2 ,
            "windSensorheightGMSL" : 10,
            "visibilitySensorheightGMSL" : 2 ,
            "wigosIdentifierSeries" :0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : stationID,
            "instrumentationForWindMeasurement" : 0
        }
        return infos




def getStationInformation (stationID) :
    try :
        stations = pd.read_csv('synop_codes/stations_infos.csv',sep=';')
        infos = {
            "stationID" : stationID,
            "stationName" : stations.loc[stations['station_id'] == int(stationID),'name'].values[0],
            "stationType" : 1,
            "latitude" : stations.loc[stations['station_id'] == int(stationID),'lat'].values[0],
            "longitude" : stations.loc[stations['station_id'] == int(stationID),'lon'].values[0],
            "stationheightGMSL" : stations.loc[stations['station_id'] == int(stationID),'ground_elevation'].values[0],
            "barometerheightGMSL" : stations.loc[stations['station_id'] == int(stationID),'station_elevation'].values[0],
            "precipitationSensorheightGMSL" : 2,
            "temperatureSensorheightGMSL" : 2 ,
            "windSensorheightGMSL" : 10,
            "visibilitySensorheightGMSL" : 2 ,
            "wigosIdentifierSeries" :0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : stationID,
            "instrumentationForWindMeasurement" : 8
        }
        return infos
    except :
        infos = {
            "stationID" : stationID,
            "stationName" : "",
            "stationType" : 1,
            "latitude" : 0,
            "longitude" : 0,
            "stationheightGMSL" : 0,
            "barometerheightGMSL" : 0,
            "precipitationSensorheightGMSL" : 2,
            "temperatureSensorheightGMSL" : 2 ,
            "windSensorheightGMSL" : 10,
            "visibilitySensorheightGMSL" : 2 ,
            "wigosIdentifierSeries" :0 ,
            "wigosIssuerOfIdentifier" : 20000 ,
            "wigosIssueNumber" : 0 ,
            "wigosLocalIdentifierCharacter" : stationID,
            "instrumentationForWindMeasurement" : 0
        }
        return infos


def getPressureChange(ppp, a ) :
    # Calculer la pression à partir du groupe 5appp
    if a == "0" or a == "1" or a == "2" or a == "3" :
        return float(ppp)*10 , int(a)
    elif a == "5" or a == "6" or a == "7" or a == "8" :
        return float(ppp)*-10 , int(a)
    elif a =="4" :
        return float(0) , int(a)
    else :
        return ppp, a
        

def getPressureLevelandGeopotentialHeight (pppp) :
    # Calculer le niveau de la pression et la hauteur geopotentielle à partir du groupe a3hhh

    a3 = int(pppp[0])
    hhh = int(pppp[1:])
    pressureLevel = 0
    GepotentialHeight = 0
    if a3 == 1 :
        pressureLevel = 1000
    elif a3 == 2 :
        pressureLevel = 925
    elif a3 == 5 :
        pressureLevel = 500
    elif a3 == 7 :
        pressureLevel = 700
    elif a3 == 8 :
        pressureLevel = 850

    if pressureLevel == 1000 :
        if hhh < 500 :
            GepotentialHeight = hhh
        else :
            GepotentialHeight = 500 - hhh
    elif pressureLevel == 925 :
        GepotentialHeight = hhh
    elif pressureLevel == 850 :
        GepotentialHeight = hhh + 1000
    elif pressureLevel == 700 :
        if hhh < 500 :
            GepotentialHeight = hhh + 3000
        else :
            GepotentialHeight = hhh + 2000
    elif pressureLevel == 500 :
        GepotentialHeight = hhh*10
    return pressureLevel*100 , GepotentialHeight


def from_C_to_K (temperature) :
    # Conversion de la température de degré Celsus en Kelvin
    return float (temperature + 273.15)


def getHumidity(air_temp, dewpoint_temp) :
    # Calculer le pourcentage de l'humidité à partir de la température de l'air et la température du point de rosée

    air = units.Quantity(air_temp, units.kelvin)
    dewpoint = units.Quantity(dewpoint_temp, units.kelvin)
    return (metpy.calc.relative_humidity_from_dewpoint(air, dewpoint).magnitude)*100


def getCloudCover(n) :
    # Calculer le pourcentage de la nébulosité des nuages
    return round((int(n)/8)*100)


def getPrecipitationAmount (RRR) :
    # Calculer la quantité de précipitations
    if int(RRR) <= 989 :
        return float(RRR)
    elif int(RRR) > 990 and int(RRR) <= 999 :
        return float(int(RRR[2]) * 0.1)
    else :
        return float(0)


def getVisibility(vv) :
    # Calculer la visibilité en km selon l'encodage VV
    tmp = int (vv)
    if tmp == 0 :
        return -0.1
    elif tmp > 0 and tmp <= 50 :
        return tmp/10
    elif tmp >= 56 and tmp <= 80 :
        return tmp - 50
    elif tmp > 80 and tmp < 89 :
        return 30 + int(vv[1])*5
    elif tmp == 89 :
        return 70
    elif tmp == 90 :
        return -0.05
    elif tmp == 91 :
        return 0.05
    elif tmp == 92 :
        return 0.2
    elif tmp == 93 :
        return 0.5
    elif tmp == 94 :
        return 1
    elif tmp == 95 :
        return 2
    elif tmp == 96 :
        return 4
    elif tmp == 97 :
        return 10
    elif tmp == 98 :
        return 20
    elif tmp == 99 :
        return 50


# def markGreaterVisibility(vv) :
#     if int(vv) == 99 or int(vv) == 89 :
#         return True
#     else :
#         return False


def getHeightOfBaseOfCloud (hh) :
    # Calculer la hauteur de la base des nuages
    tmp = int(hh)
    if tmp >=0 and tmp <= 50 :
        return float(tmp*30)
    elif tmp >= 56 and tmp < 80 : 
        return float((tmp - 50)*300)
    elif tmp > 80 and tmp < 90 :
        return float((tmp - 80)*1500 + 9000)
    else :
        return -1


def getWindSpeedmps(speed, iw) :
    # Calculer la vitesse du vent en MPS
    if iw == 1 or iw == 2 :
        return float(speed)
    elif iw == 3 or iw == 4 :
        return float(speed*0.514444)
    else :
        return 0


def bufr_encode(synop_msgs, typicalDate, file_name, output_folder, header_compilation):
    # Créer un fichier bufr dans le dossier de sortie (output_folder) à partir d'un tableau de messages Synop décodés (synop_msgs)
    if len(synop_msgs) > 0:
        ibufr = codes_bufr_new_from_samples('BUFR4')

        ivalues = np.zeros((2*len(synop_msgs) +1,),dtype='i')
        cpt = 0
        for msg in synop_msgs :
            if msg["section3"]["NsChshs"] :
                ivalues[cpt] = len(msg["section3"]["NsChshs"])
            cpt = cpt + 2
        ivalues = tuple(ivalues)

        codes_set_array(ibufr, 'inputDelayedDescriptorReplicationFactor', ivalues)
        codes_set(ibufr, 'edition', 4)
        codes_set(ibufr, 'masterTableNumber', 0)
        codes_set(ibufr, 'bufrHeaderCentre', 21)
        codes_set(ibufr, 'bufrHeaderSubCentre', 0)
        codes_set(ibufr, 'updateSequenceNumber', 0)
        codes_set(ibufr, 'dataCategory', 0)
        codes_set(ibufr, 'internationalDataSubCategory', 1)
        codes_set(ibufr, 'dataSubCategory', 0)
        codes_set(ibufr, 'masterTablesVersionNumber', 28)
        codes_set(ibufr, 'localTablesVersionNumber', 0)
        codes_set(ibufr, 'typicalYear', typicalDate["typicalYear"])
        codes_set(ibufr, 'typicalMonth', typicalDate["typicalMonth"])
        codes_set(ibufr, 'typicalDay', typicalDate["typicalDay"])
        codes_set(ibufr, 'typicalHour', typicalDate["typicalHour"])
        codes_set(ibufr, 'typicalMinute', typicalDate["typicalMinute"])
        codes_set(ibufr, 'typicalSecond', typicalDate["typicalSecond"])
        codes_set(ibufr, 'numberOfSubsets', len(synop_msgs))
        codes_set(ibufr, 'observedData', 1)
        codes_set(ibufr, 'compressedData', 0)

        # Create the structure of the data section
        codes_set_array(ibufr, 'unexpandedDescriptors', (301150,307080,))

        #ID counters
        subset = 0
        totalPrecipitationPast24Hours = 0
        cloudAmount = 0
        heightOfBaseOfCloudi = 0
        cloudType = 0
        bearingOrAzimuth = 0
        elevation = 0
        verticalSignificanceSurfaceObservations = 0
        heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = 0

        for msg in synop_msgs :
            subset += 1

            station_infos = getStationInformationFromDB (msg["section0"]["II"] + msg["section0"]["iii"] )

            codes_set(ibufr, '#' + str(subset) + '#wigosIdentifierSeries', station_infos["wigosIdentifierSeries"])
            codes_set(ibufr, '#' + str(subset) + '#wigosIssuerOfIdentifier', station_infos["wigosIssuerOfIdentifier"])
            codes_set(ibufr, '#' + str(subset) + '#wigosIssueNumber', station_infos["wigosIssueNumber"])
            codes_set(ibufr, '#' + str(subset) + '#wigosLocalIdentifierCharacter', station_infos["wigosLocalIdentifierCharacter"])

            codes_set(ibufr, '#' + str(subset) + '#blockNumber', int(msg["section0"]["II"]))
            codes_set(ibufr, '#' + str(subset) + '#stationNumber', int(msg["section0"]["iii"]))
            codes_set(ibufr, '#' + str(subset) + '#stationOrSiteName',station_infos["stationName"])
            codes_set(ibufr, '#' + str(subset) + '#stationType', station_infos["stationType"])
            codes_set(ibufr, '#' + str(subset) + '#year', int(msg["section0"]["year"]))
            codes_set(ibufr, '#' + str(subset) + '#month', int(msg["section0"]["month"]))
            codes_set(ibufr, '#' + str(subset) + '#day', int(msg["section0"]["YY"]))
            codes_set(ibufr, '#' + str(subset) + '#hour', int(msg["section0"]["GG"]))
            codes_set(ibufr, '#' + str(subset) + '#minute', 0)

            codes_set(ibufr, '#' + str(subset) + '#latitude', station_infos["latitude"])  
            codes_set(ibufr, '#' + str(subset) + '#longitude', station_infos["longitude"])
            stationheightGMSL = station_infos["stationheightGMSL"]
            if stationheightGMSL and stationheightGMSL >= -400 and stationheightGMSL <= 12707.1 :
                codes_set(ibufr, '#' + str(subset) + '#heightOfStationGroundAboveMeanSeaLevel', float(stationheightGMSL))
            else :
                codes_set(ibufr, '#' + str(subset) + '#heightOfStationGroundAboveMeanSeaLevel', CODES_MISSING_DOUBLE)
            barometerheightGMSL = station_infos["barometerheightGMSL"]
            if barometerheightGMSL and barometerheightGMSL >= -400 and barometerheightGMSL <= 12707.1 :
                codes_set(ibufr, '#' + str(subset) + '#heightOfBarometerAboveMeanSeaLevel',float(barometerheightGMSL) )
            else :
                codes_set(ibufr, '#' + str(subset) + '#heightOfBarometerAboveMeanSeaLevel',CODES_MISSING_DOUBLE )

            # Pressure
            if msg["section1"]["P0P0P0P0"] and msg["section1"]["P0P0P0P0"] != "////" :
                codes_set(ibufr, '#' + str(subset) + '#nonCoordinatePressure', float(msg["section1"]["P0P0P0P0"])*10)
            else :
                codes_set(ibufr, '#' + str(subset) + '#nonCoordinatePressure', CODES_MISSING_DOUBLE)

            if not(msg["section1"]["P0P0P0P0"]) :
                if msg["section1"]["PPPP"] and msg["section1"]["PPPP"] != "////" :
                    codes_set(ibufr, '#' + str(subset) + '#pressureReducedToMeanSeaLevel', (10000 + float(msg["section1"]["PPPP"]))*10)
                else :
                    codes_set(ibufr, '#' + str(subset) + '#pressureReducedToMeanSeaLevel', CODES_MISSING_DOUBLE)
            else :
                codes_set(ibufr, '#' + str(subset) + '#pressureReducedToMeanSeaLevel', CODES_MISSING_DOUBLE)

            if msg["section1"]["ppp5"] and msg["section1"]["ppp5"] != "///" and msg["section1"]["a5"] != "/" :
                ppp, a = getPressureChange(msg["section1"]["ppp5"],msg["section1"]["a5"])
                codes_set(ibufr, '#' + str(subset) + '#3HourPressureChange', ppp )
                codes_set(ibufr, '#' + str(subset) + '#characteristicOfPressureTendency', a )
            else :
                codes_set(ibufr, '#' + str(subset) + '#3HourPressureChange', CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#' + str(subset) + '#characteristicOfPressureTendency', CODES_MISSING_LONG)

            codes_set(ibufr, '#' + str(subset) + '#24HourPressureChange', CODES_MISSING_DOUBLE)

            if msg["section1"]["P0P0P0P0"] and msg["section1"]["P0P0P0P0"] != '////':
                PressureLevel, GepotentialHeight = getPressureLevelandGeopotentialHeight(msg["section1"]["PPPP"])
                codes_set(ibufr, '#' + str(subset) + '#pressure', float(PressureLevel))
                codes_set(ibufr, '#' + str(subset) + '#nonCoordinateGeopotentialHeight', GepotentialHeight)
            else :
                codes_set(ibufr, '#' + str(subset) + '#pressure', CODES_MISSING_DOUBLE)
                codes_set(ibufr, '#' + str(subset) + '#nonCoordinateGeopotentialHeight', CODES_MISSING_LONG)

            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["temperatureSensorheightGMSL"] != None:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["temperatureSensorheightGMSL"])
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            # Temperature
            air_temp = False
            dewpoint_temp = False
            if msg["section1"]["TTT_temperature"] and "/" not in msg["section1"]["TTT_temperature"]  :
                air_temp = from_C_to_K(float(msg["section1"]["TTT_temperature"]))
                codes_set(ibufr, '#' + str(subset) + '#airTemperature', air_temp )
            else :
                codes_set(ibufr, '#' + str(subset) + '#airTemperature', CODES_MISSING_DOUBLE)

            if msg["section1"]["TTT_dewpoint"] and "/" not in msg["section1"]["TTT_dewpoint"]  :
                dewpoint_temp = from_C_to_K(float(msg["section1"]["TTT_dewpoint"]))
                codes_set(ibufr, '#' + str(subset) + '#dewpointTemperature', dewpoint_temp )
            else :
                codes_set(ibufr, '#' + str(subset) + '#dewpointTemperature', CODES_MISSING_DOUBLE)



            # Humidity
            if dewpoint_temp and air_temp :
                codes_set(ibufr, '#' + str(subset) + '#relativeHumidity', getHumidity(air_temp, dewpoint_temp))
            else :
                codes_set(ibufr, '#' + str(subset) + '#relativeHumidity', CODES_MISSING_LONG)

            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["visibilitySensorheightGMSL"] != None:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["visibilitySensorheightGMSL"])
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            if msg["section1"]["VV"] and msg["section1"]["VV"] != "//" :
                visibility = getVisibility(msg["section1"]["VV"])
                codes_set(ibufr, '#' + str(subset) + '#horizontalVisibility', float(visibility*1000))
            else : 
                codes_set(ibufr, '#' + str(subset) + '#horizontalVisibility', CODES_MISSING_DOUBLE)



            # total daily precipitation
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["precipitationSensorheightGMSL"] != None:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["precipitationSensorheightGMSL"])
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            if msg["section1"]["RRR"] and msg["section1"]["RRR"] != "///" and msg["section1"]["tr"] :
                if msg["section1"]["tr"] == "4" or msg["section1"]["tr"] == "/" :
                    totalPrecipitationPast24Hours = totalPrecipitationPast24Hours +1
                    codes_set(ibufr, '#' + str(totalPrecipitationPast24Hours) + '#totalPrecipitationPast24Hours', getPrecipitationAmount (msg["section1"]["RRR"]))
                else :
                    totalPrecipitationPast24Hours = totalPrecipitationPast24Hours + 1
                    codes_set(ibufr, '#' + str(totalPrecipitationPast24Hours) + '#totalPrecipitationPast24Hours', CODES_MISSING_DOUBLE)
            else :
                totalPrecipitationPast24Hours = totalPrecipitationPast24Hours +1
                codes_set(ibufr, '#' + str(totalPrecipitationPast24Hours) + '#totalPrecipitationPast24Hours', CODES_MISSING_DOUBLE)



            # Total cloud cover
            # station infos about CLOUD sensor height GMSL
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            if msg["section1"]["N"] and msg["section1"]["N"] != "/" :
                codes_set(ibufr, '#' + str(subset) + '#cloudCoverTotal',getCloudCover(msg["section1"]["N"]))
            else :
                codes_set(ibufr, '#' + str(subset) + '#cloudCoverTotal', CODES_MISSING_LONG)

            if msg["section1"]["Nh"] :
                verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
                if msg["section1"]["CL"] and msg["section1"]["CL"] != "/" and msg["section1"]["CL"] != "0" :
                    codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 7)
                elif msg["section1"]["CM"] and msg["section1"]["CM"] != "/" and msg["section1"]["CM"] != "0" :
                    codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 8)
                elif msg["section1"]["CH"] and msg["section1"]["CH"] != "/" and msg["section1"]["CH"] != "0" :
                    codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 0)
                else :
                    codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 62)

                cloudAmount = cloudAmount+1
                if msg["section1"]["Nh"] == "/" :
                    codes_set(ibufr, '#' + str(cloudAmount) + '#cloudAmount', CODES_MISSING_LONG)
                else :
                    codes_set(ibufr, '#' + str(cloudAmount) + '#cloudAmount', int(msg["section1"]["Nh"]))

                heightOfBaseOfCloudi = heightOfBaseOfCloudi +1
                if msg["section3"]["NsChshs"] :
                    codes_set(ibufr, '#' + str(heightOfBaseOfCloudi) + '#heightOfBaseOfCloud', getHeightOfBaseOfCloud(msg["section3"]["NsChshs"][0]["hshs"]))
                else :    
                    codes_set(ibufr, '#' + str(heightOfBaseOfCloudi) + '#heightOfBaseOfCloud', CODES_MISSING_DOUBLE)

                cloudType = cloudType +1 
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', CL_dict[msg["section1"]["CL"]])
                cloudType = cloudType +1
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', CM_dict[msg["section1"]["CM"]]) 
                cloudType = cloudType +1
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', CH_dict[msg["section1"]["CH"]]) 
            else :
                verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
                codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 62)
                cloudAmount = cloudAmount+1
                codes_set(ibufr, '#' + str(cloudAmount) + '#cloudAmount', 0)
                heightOfBaseOfCloudi = heightOfBaseOfCloudi +1
                codes_set(ibufr, '#' + str(heightOfBaseOfCloudi) + '#heightOfBaseOfCloud', CODES_MISSING_DOUBLE)
                cloudType = cloudType +1
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', 30)
                cloudType = cloudType +1
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', 20)
                cloudType = cloudType +1
                codes_set(ibufr, '#' + str(cloudType) + '#cloudType', 10)


            # Clouds in section3
            i = 0
            if msg["section3"]["NsChshs"] :
                for NsChshs_item in msg["section3"]["NsChshs"] :
                    i = i +1 
                    verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
                    codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', i)

                    cloudAmount = cloudAmount+1
                    if NsChshs_item["Ns"] == "/" :
                        codes_set(ibufr, '#' + str(cloudAmount) + '#cloudAmount', CODES_MISSING_LONG )
                    else :
                        codes_set(ibufr, '#' + str(cloudAmount) + '#cloudAmount', int(NsChshs_item["Ns"]))

                    cloudType = cloudType +1
                    if NsChshs_item["C"] == "/" :
                        codes_set(ibufr, '#' + str(cloudType) + '#cloudType', CODES_MISSING_LONG)
                    else :
                        codes_set(ibufr, '#' + str(cloudType) + '#cloudType', int(NsChshs_item["C"]))

                    heightOfBaseOfCloudi = heightOfBaseOfCloudi +1
                    if NsChshs_item["hshs"] != "//" :
                        codes_set(ibufr, '#' + str(heightOfBaseOfCloudi) + '#heightOfBaseOfCloud', getHeightOfBaseOfCloud(NsChshs_item["hshs"]))
                    else :
                        codes_set(ibufr, '#' + str(heightOfBaseOfCloudi) + '#heightOfBaseOfCloud', CODES_MISSING_DOUBLE )


            #??????
            verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
            codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 7)      
            codes_set(ibufr, '#1#trueDirectionFromWhichAPhenomenonOrCloudsAreMovingOrInWhichTheyAreObserved', CODES_MISSING_LONG)
            verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
            codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 8)
            codes_set(ibufr, '#2#trueDirectionFromWhichAPhenomenonOrCloudsAreMovingOrInWhichTheyAreObserved', CODES_MISSING_LONG)
            verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
            codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', 9)
            codes_set(ibufr, '#3#trueDirectionFromWhichAPhenomenonOrCloudsAreMovingOrInWhichTheyAreObserved', CODES_MISSING_LONG)


            # bearing Or Azimuth
            verticalSignificanceSurfaceObservations = verticalSignificanceSurfaceObservations +1
            codes_set(ibufr, '#' + str(verticalSignificanceSurfaceObservations) + '#verticalSignificanceSurfaceObservations', CODES_MISSING_LONG)
            bearingOrAzimuth = bearingOrAzimuth +1
            codes_set(ibufr, '#' + str(bearingOrAzimuth) + '#bearingOrAzimuth', CODES_MISSING_DOUBLE)
            elevation = elevation +1
            codes_set(ibufr, '#' + str(elevation) + '#elevation', CODES_MISSING_DOUBLE)
            cloudType = cloudType +1
            codes_set(ibufr, '#' + str(cloudType) + '#cloudType', CODES_MISSING_LONG)
            bearingOrAzimuth = bearingOrAzimuth +1
            codes_set(ibufr, '#' + str(bearingOrAzimuth) + '#bearingOrAzimuth', CODES_MISSING_DOUBLE)
            elevation = elevation +1
            codes_set(ibufr, '#' + str(elevation) + '#elevation', CODES_MISSING_DOUBLE)


            # Snow
            if msg["section3"]["E_snow"] and msg["section3"]["E_snow"] != "/" :
                codes_set(ibufr, '#' + str(subset) + '#stateOfGround', int(msg["section3"]["E_snow"]))
            else :
                codes_set(ibufr, '#' + str(subset) + '#stateOfGround', CODES_MISSING_LONG)

            if msg["section3"]["sss_snow"] and msg["section3"]["sss_snow"] != "///" :
                codes_set(ibufr, '#' + str(subset) + '#totalSnowDepth', float(msg["section3"]["sss_snow"]))
            else :
                codes_set(ibufr, '#' + str(subset) + '#totalSnowDepth', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str(subset) + '#groundMinimumTemperaturePast12Hours', CODES_MISSING_DOUBLE)


            # Present weather
            if msg["section1"]["ww"] and msg["section1"]["ww"] != "//" :
                codes_set(ibufr, '#' + str(subset) + '#presentWeather', int(msg["section1"]["ww"]) )
            elif msg["section1"]["ww"] == "//" :
                codes_set(ibufr, '#' + str(subset) + '#presentWeather', CODES_MISSING_LONG)
            else :
                codes_set(ibufr, '#' + str(subset) + '#presentWeather', 508)
            codes_set(ibufr, '#' + str((subset-1)*17 +1) + '#timePeriod', -6)


            # Past weather
            if msg["section1"]["W1"] and msg["section1"]["W1"] != "/" :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather1', int(msg["section1"]["W1"]) )
            elif msg["section1"]["W1"] == "/" :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather1', CODES_MISSING_LONG)
            else :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather1', 10)

            if msg["section1"]["W2"] and msg["section1"]["W2"] != "/" :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather2', int(msg["section1"]["W2"]) )
            elif msg["section1"]["W2"] == "/" :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather2', CODES_MISSING_LONG)
            else :
                codes_set(ibufr, '#' + str(subset) + '#pastWeather2', 10)


            # Total Sunshine 
            codes_set(ibufr, '#' + str((subset-1)*17 +2 ) + '#timePeriod', -1)   
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalSunshine', CODES_MISSING_LONG)

            codes_set(ibufr, '#' + str((subset-1)*17 +3 ) + '#timePeriod', -24)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#totalSunshine', CODES_MISSING_LONG)


            # Precipitation details
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["precipitationSensorheightGMSL"]:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["precipitationSensorheightGMSL"])
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            if msg["section1"]["RRR"] and msg["section1"]["RRR"] != "///" and msg["section1"]["tr"] :
                time_period = 0 
                if msg["section1"]["tr"] == "4" or msg["section1"]["tr"] == "/" :
                    time_period = -24
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "1" :
                    time_period = -6
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "2" :
                    time_period = -12
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "3" :
                    time_period = -18
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "5" :
                    time_period = -1
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "6" :
                    time_period = -2
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "7" :
                    time_period = -3
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "8" :
                    time_period = -9
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                elif msg["section1"]["tr"] == "9" :
                    time_period = -15
                    codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', time_period )
                    codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', getPrecipitationAmount (msg["section1"]["RRR"]))
                else :
                   codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', CODES_MISSING_LONG)
                codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', CODES_MISSING_DOUBLE)
            else :
                codes_set(ibufr, '#' + str((subset-1)*17 +4 ) + '#timePeriod', CODES_MISSING_LONG)
                codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#totalPrecipitationOrTotalWaterEquivalent', CODES_MISSING_DOUBLE)

            codes_set(ibufr, '#' + str((subset-1)*17 +5 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#totalPrecipitationOrTotalWaterEquivalent', CODES_MISSING_DOUBLE)


            # Max/Min temperature
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["temperatureSensorheightGMSL"]:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["temperatureSensorheightGMSL"])
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG)

            codes_set(ibufr, '#' + str((subset-1)*17 +6 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*17 +7 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str(subset) + '#maximumTemperatureAtHeightAndOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*17 +8 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*17 +9 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str(subset) + '#minimumTemperatureAtHeightAndOverPeriodSpecified', CODES_MISSING_DOUBLE)


            # Wind
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            if station_infos["windSensorheightGMSL"]:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', station_infos["windSensorheightGMSL"]) 
            else:
                codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_LONG) 

            codes_set(ibufr, '#' + str(subset) + '#instrumentationForWindMeasurement', station_infos["instrumentationForWindMeasurement"])
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#timeSignificance', 2)
            codes_set(ibufr, '#' + str((subset-1)*17 +10 ) + '#timePeriod', -10) 

            if msg["section1"]["dd"] and msg["section1"]["dd"] != "//" and msg["section1"]["dd"] != "99" :
                codes_set(ibufr, '#' + str(subset) + '#windDirection', int(msg["section1"]["dd"])*10 ) 
            else :
                codes_set(ibufr, '#' + str(subset) + '#windDirection', CODES_MISSING_LONG)

            if msg["section1"]["ff"] and msg["section1"]["ff"] != "//" and msg["section1"]["ff"] != "99" :
                codes_set(ibufr, '#' + str(subset) + '#windSpeed', getWindSpeedmps(int(msg["section1"]["ff"]), int(msg["section0"]["iw"])))
            elif msg["section1"]["ff"] == "99" :
                if msg["section1"]["fff00"] and msg["section1"]["fff00"]!= "///" :
                    codes_set(ibufr, '#' + str(subset) + '#windSpeed', getWindSpeedmps(int(msg["section1"]["fff00"]), int(msg["section0"]["iw"])))
                else :
                    codes_set(ibufr, '#' + str(subset) + '#windSpeed', getWindSpeedmps(int(msg["section1"]["ff"]), int(msg["section0"]["iw"])))
            else :
                codes_set(ibufr, '#' + str(subset) + '#windSpeed', CODES_MISSING_DOUBLE)


            # Wind Gust
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#timeSignificance', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*17 +11 ) + '#timePeriod', -10)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#maximumWindGustDirection', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#maximumWindGustSpeed', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*17 +12 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#maximumWindGustDirection', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#maximumWindGustSpeed', CODES_MISSING_DOUBLE)


            #evaporation & radiation
            # station infos about evaporation sensor height GMSL
            heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi = heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi +1
            codes_set(ibufr, '#' + str(heightOfSensorAboveLocalGroundOrDeckOfMarinePlatformi) + '#heightOfSensorAboveLocalGroundOrDeckOfMarinePlatform', CODES_MISSING_DOUBLE)

            codes_set(ibufr, '#' + str((subset-1)*17 +13 ) + '#timePeriod', -24)
            codes_set(ibufr, '#' + str(subset) + '#typeOfInstrumentationForEvaporationMeasurement', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str(subset) + '#evaporation', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*17 +14 ) + '#timePeriod', -1)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#longWaveRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#shortWaveRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#netRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#globalSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#diffuseSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +1) + '#directSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*17 +15 ) + '#timePeriod', -24)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#longWaveRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#shortWaveRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#netRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#globalSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#diffuseSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*2 +2) + '#directSolarRadiationIntegratedOverPeriodSpecified', CODES_MISSING_DOUBLE)
            codes_set(ibufr, '#' + str((subset-1)*17 +16 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str((subset-1)*17 +17 ) + '#timePeriod', CODES_MISSING_LONG)
            codes_set(ibufr, '#' + str(subset) + '#temperatureChangeOverSpecifiedPeriod', CODES_MISSING_LONG)

        # Encode the keys back in the data section
        codes_set(ibufr, 'pack', 1)

        # outfile = open(output_folder + file_name + '.bufr', 'wb')
        outfile = open(output_folder + file_name, 'wb')
        outfile.write(header_compilation.encode("ISO-8859-1") + b"\r\r\n")
        codes_write(ibufr, outfile)
        # print ("Created output BUFR file '"+ file_name + ".bufr'")
        codes_release(ibufr)
    else:
        outfile = open(output_folder + file_name, 'wb')
        outfile.write(header_compilation.encode("ISO-8859-1") + b"\r\r\n")
        outfile.write(b'NIL=')
        outfile.close()

def from_decodedSynop_to_BUFR(bulletin, typicalDate, file_name, output_folder, header_compilation):
    # Lancer la création d'un BUFR à partir d'un bulletin transformé en un tableau de messages Synop décodés 
    try:
        bufr_encode(bulletin,typicalDate, file_name,output_folder, header_compilation)
        return True
    except CodesInternalError :
        print("Impossible de convertir la liste des messages du fichier " + file_name + " en bufr")
        traceback.print_exc(file=sys.stderr)
        return False

