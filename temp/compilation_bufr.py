from ametcom2_backend.settings import FICHIER_ARCHIVE
from eccodes import *

def compilation_temp_bufr(list_messages, autoriser_null, YYGGgg, now, header_compilation, chemin_fichier):
    from station.models import Station

    bufr_messages = []
    message_lengths = []
    station_oaci = []
    for station in list_messages:
        station_oaci.append(station)
        bufr_file = open(FICHIER_ARCHIVE + list_messages[station], 'rb')
        while 1:
            # get handle for message
            bufr_sub = codes_bufr_new_from_file(bufr_file)
            if bufr_sub is None:
                break
            codes_set(bufr_sub, 'unpack', 1)
            numberOfSubsets = codes_get(bufr_sub, 'numberOfSubsets')
            for i in range(1, numberOfSubsets + 1):
                keys = codes_get_array(bufr_sub, 'expandedAbbreviations')
                values = []
                key_to_drop = []
                length = 0
                for key in keys:
                    try:
                        val = codes_get_array(bufr_sub, key)
                        if len(val) > length:
                            length = len(val)
                        values.append(val)
                    except:
                        key_to_drop.append(key)
                        pass
                final_keys = [ key for key in keys if key not in key_to_drop ]
                bufr_messages.append(
                    {
                        "keys": final_keys,
                        "values": values
                    }
                )
                message_lengths.append(length)
            codes_release(bufr_sub)
    station_list = Station.objects.filter(code_oaci__in=station_oaci).order_by("code_oaci")
    outputfile = open(chemin_fichier, 'wb')
    outputfile.write(header_compilation.encode('ISO-8859-1') + b"\r\r\n")
    if len(message_lengths) > 0:
        ibufr = codes_bufr_new_from_samples('BUFR4')
        codes_set_array(ibufr, 'inputExtendedDelayedDescriptorReplicationFactor', tuple(message_lengths))
        codes_set(ibufr, 'edition', 4)
        codes_set(ibufr, 'masterTableNumber', 0)
        codes_set(ibufr, 'bufrHeaderCentre', 21)
        codes_set(ibufr, 'bufrHeaderSubCentre', 0)
        codes_set(ibufr, 'updateSequenceNumber', 0)
        codes_set(ibufr, 'dataCategory', 0)
        codes_set(ibufr, 'internationalDataSubCategory', 1)
        codes_set(ibufr, 'dataSubCategory', 0)
        codes_set(ibufr, 'masterTablesVersionNumber', 31)
        codes_set(ibufr, 'localTablesVersionNumber', 0)
        codes_set(ibufr, 'typicalYear', now.year)
        codes_set(ibufr, 'typicalMonth', now.month)
        codes_set(ibufr, 'typicalDay', now.day)
        codes_set(ibufr, 'typicalHour', int(YYGGgg[2:4]))
        codes_set(ibufr, 'typicalMinute', int(YYGGgg[4:]))
        codes_set(ibufr, 'typicalSecond', 0)
        codes_set(ibufr, 'numberOfSubsets', len(message_lengths))
        codes_set(ibufr, 'observedData', 1)
        codes_set(ibufr, 'compressedData', 0)
        codes_set_array(ibufr, 'unexpandedDescriptors', (301150, 309052))
        statique_keys = ['blockNumber', 'stationNumber', 'shipOrMobileLandStationIdentifier', 'radiosondeType',
                        'solarAndInfraredRadiationCorrection', 'trackingTechniqueOrStatusOfSystem', 'measuringEquipmentType',
                        'timeSignificance', 'year', 'month', 'day', 'hour', 'minute', 'second', 'latitude', 'longitude',
                        'heightOfStationGroundAboveMeanSeaLevel', 'heightOfBarometerAboveMeanSeaLevel', 'height',
                        'stationElevationQualityMarkForMobileStations', 'verticalSignificanceSurfaceObservations', 'cloudAmount',
                        'heightOfBaseOfCloud', 'verticalSignificanceSurfaceObservations', 'oceanographicWaterTemperature',
                        'extendedDelayedDescriptorReplicationFactor']
        subset = 0
        upper = 0
        for station_object, bufr_message in zip(station_list, bufr_messages):
            final_keys = bufr_message["keys"]
            values = bufr_message["values"]
            length = message_lengths[subset]
            subset = subset + 1
            if station_object.code_wigos != None and station_object.code_wigos != "":
                code_wigos = station_object.code_wigos.split("-")
                try:
                    codes_set(ibufr, '#' + str(subset) + '#wigosIdentifierSeries', int(code_wigos[0]))
                    codes_set(ibufr, '#' + str(subset) + '#wigosIssuerOfIdentifier', int(code_wigos[1]))
                    codes_set(ibufr, '#' + str(subset) + '#wigosIssueNumber', int(code_wigos[2]))
                    codes_set(ibufr, '#' + str(subset) + '#wigosLocalIdentifierCharacter', code_wigos[3].split("|")[0])
                except Exception as e:
                    print(e)
                    pass
            for j in range(length):
                for index, key in enumerate(final_keys):
                    # write values based on key and index
                    try:
                        if key in statique_keys:
                            if values[index][j] < 2147483647:
                                codes_set(ibufr, '#' + str(subset) + '#' + key, values[index][j])
                        else:
                            # codes_set(ibufr, "#" + str((subset-1)*17 + j + 1 ) + "#" + key, values[index][j])
                            codes_set(ibufr, "#" + str(upper + 1) + "#" + key, values[index][j])
                    except Exception as e:
                        # print(e)
                        pass
                upper = upper + 1
        # Create the structure of the data section
        codes_set(ibufr, 'pack', 1)
        codes_write(ibufr, outputfile)
        codes_release(ibufr)
    #elif autoriser_null:
    else:
        outputfile.write(b"NIL=")
        outputfile.close()
