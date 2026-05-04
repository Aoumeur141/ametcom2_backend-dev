from xml.etree.ElementTree import SubElement
import xml.etree.cElementTree as ET
import uuid
import datetime
import xml.dom.minidom
import pandas as pd
from .cloud_density_list import cloud_density_list


def get_date_from_str (dd,hh,mm) :
    """
    Décode le jour l'heure et les minutes à partir du message
    dd: jour (str)
    hh: heure (str)
    mm: minute (str)
    return: year (str), month (str), day (str), hour (str), minute (str)
    """
    today = datetime.datetime.now(datetime.timezone.utc)

    day = dd
    hour = hh
    minute = mm
    if ( (int(today.strftime("%d")) == 1) and (int(dd) != 1) ) :
        if (int(today.strftime("%m")) == 1) :
            year = str(int(today.strftime("%Y")) -1)
            month = "12"
        else :
            year = today.strftime("%Y")
            month = str(int(today.strftime("%m")) -1 )
    elif ((int(dd) == 1) and ((int(today.strftime("%d")) != 1))) :
        if (int(today.strftime("%m")) == 12) :
            year = str(int(today.strftime("%Y")) +1)
            month = "1"
        else :
            year = today.strftime("%Y")
            month = str(int(today.strftime("%m")) + 1)
    else :
        year = today.strftime("%Y")
        month = today.strftime("%m") 
    return year,month,day,hour,minute              
                            

def convertCompilation(data, output_file_folder_path, header_compilation) :
    """
    Met à jour la balise d'entête du fichier XML
    data: dictionnaire d'un bulletin (METAR/SPECI).
    output_file_folder_path: chemin du repertoire ou doit être enregistré le fichier.
    Retourne le chemin du fichier
    """
    root, filename = convert_compile_bulletin(data)
    filename += "_" + str(uuid.uuid4())
    # xml_file = open(output_file_folder_path + filename+ ".xml", "w")
    xml_file = open(output_file_folder_path + filename, "w")
    xml_file.write(header_compilation + "\r\r\n")
    xml_string = str(ET.tostring(root))

    xml_string = xml_string[2:-1]
    dom = xml.dom.minidom.parseString(xml_string)
    pretty_xml_as_string = dom.toprettyxml()
    pretty_xml_as_string = pretty_xml_as_string.replace(
        '<?xml version="1.0" ?>', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    )
    xml_file.write(pretty_xml_as_string)
    return filename


def convert_message(msg, header, root) :
    """
    Convertit une observation au format IWXXM 
    msg: l'observation décodée
    header: l'entête de l'observation
    root: racine du fichier XML
    """
    time_begin_convert_metar = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    doc_root = ET.SubElement(root, "collect:meteorologicalInformation")
    if msg["TYPE"] == "METAR" :
        doc_root = ET.SubElement(doc_root, "iwxxm:METAR")
    else :
        doc_root = ET.SubElement(doc_root, "iwxxm:SPECI")
    if (msg["AUTO"]) :
        doc_root.set("automatedStation", "true")
    else :
        doc_root.set("automatedStation", "false")
    doc_root.set("xmlns:iwxxm", "http://icao.int/iwxxm/3.0")
    doc_root.set("xmlns:gss", "http://www.isotc211.org/2005/gss")
    doc_root.set("xmlns:gsr", "http://www.isotc211.org/2005/gsr")
    doc_root.set("xmlns:gts", "http://www.isotc211.org/2005/gts")
    doc_root.set("xmlns:gml", "http://www.opengis.net/gml/3.2")
    doc_root.set("xmlns:opm", "http://def.wmo.int/opm/2013")
    doc_root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance") 
    doc_root.set("xmlns:aixm", "http://www.aixm.aero/schema/5.1.1")
    doc_root.set("xmlns:metce", "http://def.wmo.int/metce/2013")
    doc_root.set("xmlns:gco", "http://www.isotc211.org/2005/gco")
    doc_root.set("xmlns:om", "http://www.opengis.net/om/2.0")
    doc_root.set("xmlns:gmd", "http://www.isotc211.org/2005/gmd")
    doc_root.set("xmlns:xlink", "http://www.w3.org/1999/xlink")

    if msg["COR"]:
        doc_root.set("reportStatus", "CORRECTION")
    #elif msg["NIL"]:
    #    doc_root.set("reportStatus", "MISSING")
    else:
        doc_root.set("reportStatus", "NORMAL")

    doc_root.set("permissibleUsage", "OPERATIONAL") 
    doc_root.set("translatedBulletinID", 
                    header["T1T2"]+
                    header["A1A2"]+ 
                    header["NUMBER"]+ 
                    header["CCCC"]+ 
                    header["DATE"]["DAY"]+ 
                    header["DATE"]["TIME"]["HH"]+ 
                    header["DATE"]["TIME"]["MM"])
    doc_root.set("translatedBulletinReceptionTime", time_begin_convert_metar+"Z")
    doc_root.set("translationCentreDesignator", "DAMM")
    doc_root.set("translationCentreName", "ALGER")


    doc = ET.SubElement(doc_root, "iwxxm:issueTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    doc.text =  header["DATE"]["YEAR"] + "-" + \
                header["DATE"]["MONTH"] + "-" + \
                header["DATE"]["DAY"] + "T" +\
                header["DATE"]["TIME"]["HH"] + ":" + header["DATE"]["TIME"]["MM"] + ":00Z"
    

    doc = ET.SubElement(doc_root, "iwxxm:aerodrome")
    doc = ET.SubElement(doc, "aixm:AirportHeliport")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:AirportHeliportTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:locationIndicatorICAO")
    doc1.text = msg["CCCC"]


    doc = ET.SubElement(doc_root, "iwxxm:observationTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    doc.text = msg["year"] + "-" + msg["month"] + "-" + msg["YY"] + "T" + msg["GG"] + ":" + msg["ggZ"] + ":00Z"
    
    if msg["NIL"] :
        doc = ET.SubElement (doc_root, "iwxxm:observation")
        doc.set("nilReason", "http://codes.wmo.int/common/nil/missing")
    else :
        doc = ET.SubElement (doc_root, "iwxxm:observation")
        doc = ET.SubElement( doc , "iwxxm:MeteorologicalAerodromeObservation")
        if msg["CAVOK"] : 
            doc.set("cloudAndVisibilityOK", "true")
        else : 
            doc.set("cloudAndVisibilityOK", "false")
        doc.set("gml:id", "uuid." + str(uuid.uuid1()))
        doc1 = ET.SubElement(doc, "iwxxm:airTemperature")
        if msg["TT_prime"] == "//" :
            doc1.set("xsi:nil", "true")
            doc1.set("uom", "N/A")
            doc1.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
        else :
            doc1.set("uom", "Cel")
            doc1.text = str(float(msg["TT_prime"]))
        doc1 = ET.SubElement(doc, "iwxxm:dewpointTemperature")
        if msg["TdTd_prime"] == "//" :
            doc1.set("xsi:nil", "true")
            doc1.set("uom", "N/A")
            doc1.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
        else :
            doc1.set("uom", "Cel")
            doc1.text = str(float(msg["TdTd_prime"]))
        
        doc1 = ET.SubElement(doc, "iwxxm:qnh")
        if msg["PHPHPHPH"] and msg["PHPHPHPH"] != "////":
            doc1.set("uom", "hPa")
            doc1.text = str(float(msg["PHPHPHPH"]))
        else :
            doc1.set("xsi:nil", "true")
            doc1.set("uom", "N/A")
            doc1.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
        
        doc1 = ET.SubElement(doc, "iwxxm:surfaceWind")
        if msg["VRB"] :
            doc1 = ET.SubElement(doc1, "iwxxm:AerodromeSurfaceWind")
            doc1.set("variableWindDirection", "true")
        else :
            doc1 = ET.SubElement(doc1, "iwxxm:AerodromeSurfaceWind")
            doc1.set("variableWindDirection", "false")
            if msg["ddd"] == "///" :
                doc2 = ET.SubElement(doc1, "iwxxm:meanWindDirection")
                doc2.set("xsi:nil", "true")
                doc2.set("uom", "N/A")
                doc2.set("nilReason", "http://codes.wmo.int/common/nil/missing")
            else :
                doc2 = ET.SubElement(doc1, "iwxxm:meanWindDirection")
                doc2.set ("uom", "deg")
                doc2.text = str(float(msg["ddd"]))
        if msg["ff"] and msg["ff"] != "//" :
            doc2 = ET.SubElement(doc1, "iwxxm:meanWindSpeed")
            if msg["unite_vent"] == "MPS" :
                doc2.set ("uom", "m/s")
            if msg["unite_vent"] == "KT" :
                doc2.set ("uom", "[kn_i]")
            doc2.text = str(float(msg["ff"]))
        else :
            doc2 = ET.SubElement(doc1, "iwxxm:meanWindSpeed")
            doc2.set("xsi:nil", "true")
            doc2.set("uom", "N/A")
            doc2.set("nilReason", "http://codes.wmo.int/common/nil/missing")
        
        if msg["dndndn"] and msg["dxdxdx"] :
            doc2 = ET.SubElement(doc1, "iwxxm:extremeClockwiseWindDirection")
            doc2.set("uom","deg")
            doc2.text = msg["dxdxdx"]
            doc2 = ET.SubElement(doc1, "iwxxm:extremeCounterClockwiseWindDirection")
            doc2.set("uom","deg")
            doc2.text = msg["dndndn"]

        

        if not(msg["CAVOK"]) :
            doc1 = ET.SubElement(doc, "iwxxm:visibility")
            doc1 = ET.SubElement(doc1, "iwxxm:AerodromeHorizontalVisibility")
            if msg["VVVV"] == "////" :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("xsi:nil", "true")
                doc2.set("uom", "N/A")
                doc2.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
            elif int(msg["VVVV"]) == 9999 :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("uom","m")
                doc2.text = "10000.0"
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibilityOperator")
                doc2.text = "ABOVE"
            else :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("uom","m")
                doc2.text = str(float(msg["VVVV"]))
        
        for rvr in msg["tabRVRVR"] :
            doc1 = ET.SubElement(doc, "iwxxm:rvr")
            doc1 = ET.SubElement(doc1, "iwxxm:AerodromeRunwayVisualRange")
            if rvr["i"] == "U" :
                doc1.set("pastTendency", "UPWARD")
            elif rvr["i"] == "D" :
                doc1.set("pastTendency", "DOWNWARD")
            elif rvr["i"] == "N" : 
                doc1.set("pastTendency", "NO_CHANGE")
            doc2 = ET.SubElement(doc1, "iwxxm:runway")
            doc2.set("xlink:type", "simple")
            doc2 = ET.SubElement(doc2, "aixm:RunwayDirection")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc2 = ET.SubElement(doc2, "aixm:timeSlice")
            doc2 = ET.SubElement(doc2, "aixm:RunwayDirectionTimeSlice")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc3 = ET.SubElement(doc2, "gml:validTime")
            doc3 = ET.SubElement(doc2, "aixm:interpretation")
            doc3.text = "SNAPSHOT"
            doc3 = ET.SubElement(doc2, "aixm:designator")
            doc3.text = rvr["RDRDR"]
            if rvr["pos"] :
                doc3.text+= rvr["pos"]
            doc3 = ET.SubElement(doc2, "aixm:trueBearing")
            doc3.text = rvr["RDRDR"]
            if rvr["pos"] :
                doc2.text+= rvr["pos"]
            doc3 = ET.SubElement(doc1, "iwxxm:meanRVR" )
            doc3.set("uom", "m")
            if rvr["VRVRVRVR"][0] == "M" :
                doc3.text = str(float(rvr["VRVRVRVR"][1:]))
                doc3 = ET.SubElement(doc1, "iwxxm:meanRVROperator")
                doc3.text = "BELOW"
            elif rvr["VRVRVRVR"][0] == "P" :
                doc3.text = str(float(rvr["VRVRVRVR"][1:]))
                doc3 = ET.SubElement(doc1, "iwxxm:meanRVROperator")
                doc3.text = "ABOVE"
            else :
                doc3.text = str(float(rvr["VRVRVRVR"]))

            
        for phen in msg["phenomen"] :
            doc1 = ET.SubElement(doc, "iwxxm:presentWeather")
            if phen == "//" : 
                doc1.set( "nilReason", "http://codes.wmo.int/common/nil/notObservable")
            else :
                phenomenas = pd.read_csv('metar_codes/WW_names.csv')
                doc1.set("xlink:href", "http://codes.wmo.int/306/4678/" + phen)
                doc1.set("xlink:title", phenomenas.loc[phenomenas['notation'] == phen,'name'].values[0])
        
        if len(msg["tableauNuages"]) != 0 :
            doc1_cl = ET.SubElement(doc, "iwxxm:cloud")
            first = True
            for cloud in msg["tableauNuages"] :
                if cloud["NsNsNs"] :
                    if first :
                        doc1 = ET.SubElement(doc1_cl, "iwxxm:AerodromeCloud")
                        first = False
                    doc2 = ET.SubElement(doc1, "iwxxm:layer")
                    doc2 = ET.SubElement(doc2, "iwxxm:CloudLayer")
                    doc3 = ET.SubElement(doc2, "iwxxm:amount")
                    if (cloud["NsNsNs"] == "///") :
                        doc3.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc3.set("xsi:nil","true")
                    else :
                        doc3.set("xlink:href", "http://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome/" + cloud["NsNsNs"])
                        for obj in cloud_density_list :
                            if obj["name"] == cloud["NsNsNs"] :
                                doc3.set("xlink:title",  obj["description"])
                    doc3 = ET.SubElement(doc2, "iwxxm:base")
                    if (cloud["hshshs"] == "///") :
                        doc3.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc3.set("uom", "N/A")
                        doc3.set("xsi:nil", "true")
                    else :
                        doc3.set("uom", "[ft_i]")
                        doc3.text = str(float(cloud["hshshs"]) * 100)
                    if cloud["TCU"] :
                        doc3 = ET.SubElement(doc2, "iwxxm:cloudType")
                        doc3.set("xlink:href", "http://codes.wmo.int/49-2/SigConvectiveCloudType/TCU")
                    if cloud["CB"] :
                        doc3 = ET.SubElement(doc2, "iwxxm:cloudType")
                        doc3.set("xlink:href", "http://codes.wmo.int/49-2/SigConvectiveCloudType/CB")
                elif cloud["VV"] :
                    if first :
                        doc1 = ET.SubElement(doc1_cl, "iwxxm:AerodromeCloud")
                        first = False
                    doc2 = ET.SubElement(doc1, "iwxxm:verticalVisibility")
                    if cloud["VV"] == "///" :
                        doc2.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc2.set("uom", "N/A")
                        doc2.set("xsi:nil", "true")
                    else :
                        doc2.set("uom", "[ft_i]")
                        doc2.text = str (int(cloud["VV"]) * 100)
                elif cloud["NCD"] :
                    doc1_cl.set ("nilReason","http://codes.wmo.int/common/nil/notDetectedByAutoSystem")
                elif cloud["NSC"] :
                    doc1_cl.set ("nilReason","http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")
                    doc1_cl.set("xsi:nil", "true")

        if msg["REww_prime"] :
            doc1 = ET.SubElement(doc , "iwxxm:recentWeather")
            doc1.set ("xlink:href","http://codes.wmo.int/306/4678/" + msg["REww_prime"][2:])  
            if msg["WSRDRDR"] :
                doc1 = ET.SubElement(doc , "iwxxm:windShear")
                doc1 = ET.SubElement(doc1, "iwxxm:AerodromeWindShear")
                doc1 = ET.SubElement(doc1, "iwxxm:runway")
                doc1 = ET.SubElement(doc1, "aixm:RunwayDirection")
                doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
                doc1 = ET.SubElement(doc1, "aixm:timeSlice")
                doc1 = ET.SubElement(doc1, "aixm:RunwayDirectionTimeSlice")
                doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
                doc2 = ET.SubElement(doc1, "gml:validTime")
                doc2 = ET.SubElement(doc1, "aixm:interpretation")
                doc2.text = "SNAPSHOT"
                doc2 = ET.SubElement(doc1, "aixm:designator")
                doc2.text = msg["WSRDRDR"][1:]
            if msg["WSALLRWY"] :
                doc1 = ET.SubElement(doc , "iwxxm:windShear")
                doc1 = ET.SubElement(doc1, "iwxxm:AerodromeWindShear")
                doc1.set("allRunways", "true")
            if msg["WTSTS"] :
                doc1 = ET.SubElement(doc , "iwxxm:seaCondition")
                doc1 = ET.SubElement(doc1, "iwxxm:AerodromeSeaCondition")
                doc2 = ET.SubElement(doc1,"iwxxm:seaSurfaceTemperature" )
                doc2.set("uom", "Cel")
                doc2.text = msg["WTSTS"]
                if (msg["SS"]) :
                    doc2 = ET.SubElement(doc1,"iwxxm:seaState" )
                    doc2.set("xlink:href","http://codes.wmo.int/bufr4/codeflag/0-22-061/" + msg["SS"][1:] )
                if (msg["HHSHSHS"]) :
                    doc2 = ET.SubElement(doc1,"iwxxm:significantWaveHeight" )
                    doc2.set("uom", "m")
                    doc2.text = str (float(msg["HHSHSHS"][1:])/10)
            
            if msg["RDRDR_ERCReReRBRBR"] :
                doc1 = ET.SubElement(doc , "iwxxm:runwayState")
                doc1 = ET.SubElement(doc1, "iwxxm:AerodromeRunwayState")
                doc1.set("allRunways", "false")
                doc2 = ET.SubElement(doc1, "iwxxm:runway")
                doc2 = ET.SubElement(doc2, "aixm:RunwayDirection")
                doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
                doc2 = ET.SubElement(doc2, "aixm:timeSlice")
                doc2 = ET.SubElement(doc2, "aixm:RunwayDirectionTimeSlice")
                doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
                doc3 = ET.SubElement(doc2, "gml:validTime")
                doc3 = ET.SubElement(doc2, "aixm:interpretation")
                doc3.text = "SNAPSHOT"
                doc3 = ET.SubElement(doc2, "aixm:designator")
                doc3.text = msg["RDRDR_ERCReReRBRBR"][1:3]
                if (msg["RDRDR_ERCReReRBRBR"][5:8] != "CLRD") :
                    doc2 = ET.SubElement(doc1, "iwxxm:depositType")
                    if (msg["RDRDR_ERCReReRBRBR"][5] == "/") :
                        doc2.set ("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                    else :
                        doc2.set ("xlink:href", "http://codes.wmo.int/bufr4/codeflag/0-20-086/" + msg["RDRDR_ERCReReRBRBR"][5])
                    doc2 = ET.SubElement(doc1, "iwxxm:contamination")
                    if (msg["RDRDR_ERCReReRBRBR"][6] == "/") :
                        doc2.set ("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                    else :
                        doc2.set ("xlink:href", "http://codes.wmo.int/bufr4/codeflag/0-20-087/" + msg["RDRDR_ERCReReRBRBR"][6])
                    doc2 = ET.SubElement(doc1, "iwxxm:depthOfDeposit")
                    if (msg["RDRDR_ERCReReRBRBR"][7:8] == "//") :
                        doc2.set ("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc2.set ("uom","N/A") 
                        doc2.set ("xsi:nil","true")
                    else :
                        doc2.set ("uom", "mm")
                        doc2.text =  msg["RDRDR_ERCReReRBRBR"][7:8]
                doc2 = ET.SubElement(doc1, "iwxxm:estimatedSurfaceFrictionOrBrakingAction")
                if msg["RDRDR_ERCReReRBRBR"][8:] == "//" :
                    doc2.set ("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                else : 
                    doc2.set ("xlink:href", "http://codes.wmo.int/bufr4/codeflag/0-20-087/" + msg["RDRDR_ERCReReRBRBR"][8:])

        if msg["listePrevision"]["TTTTT"] :
            prevision_xml (msg["listePrevision"], doc_root, header["DATE"])
        time_end_convert_metar = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        doc_root.set("translationTime",time_end_convert_metar + "Z")
        doc_root.set("gml:id", "uuid." + str(uuid.uuid1()))
             

def convert_compile_bulletin(data) :
    """
    Convertit tous le bulletin (entête + messages)
    data: dictionnnaire du bulletin décodé
    retourne la racine du fichier XML et son nom
    """
    # time_begin_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    root = ET.Element("collect:MeteorologicalBulletin")
    root.set("gml:id", "uuid." + str(uuid.uuid1()))
    root.set("xsi:schemaLocation", "http://def.wmo.int/collect/2014 http://schemas.wmo.int/collect/1.2/collect.xsd http://icao.int/iwxxm/3.0 http://schemas.wmo.int/iwxxm/3.0.0/iwxxm.xsd") 
    root.set("xmlns:iwxxm", "http://icao.int/iwxxm/3.0")
    root.set("xmlns:gss", "http://www.isotc211.org/2005/gss")
    root.set("xmlns:gsr", "http://www.isotc211.org/2005/gsr")
    root.set("xmlns:gts", "http://www.isotc211.org/2005/gts")
    root.set("xmlns:gml", "http://www.opengis.net/gml/3.2")
    root.set("xmlns:opm", "http://def.wmo.int/opm/2013")
    root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance") 
    root.set("xmlns:aixm", "http://www.aixm.aero/schema/5.1.1")
    root.set("xmlns:metce", "http://def.wmo.int/metce/2013")
    root.set("xmlns:gco", "http://www.isotc211.org/2005/gco")
    root.set("xmlns:collect", "http://def.wmo.int/collect/2014")
    root.set("xmlns:om", "http://www.opengis.net/om/2.0")
    root.set("xmlns:gmd", "http://www.isotc211.org/2005/gmd")
    root.set("xmlns:xlink", "http://www.w3.org/1999/xlink")


    for msg in data["BULLETIN"] :
        convert_message(msg, data["HEADER"], root)


    
    doc = ET.SubElement(root,"collect:bulletinIdentifier")
    file_name = "A_L" + \
                data["HEADER"]["T1T2"][1]+ \
                data["HEADER"]["A1A2"]+ \
                data["HEADER"]["NUMBER"]+ \
                data["HEADER"]["CCCC"]+ \
                data["HEADER"]["DATE"]["DAY"]+ \
                data["HEADER"]["DATE"]["TIME"]["HH"]+ \
                data["HEADER"]["DATE"]["TIME"]["MM"] + \
                "_C_" + \
                data["HEADER"]["CCCC"] + "_" + \
                data["HEADER"]["DATE"]["YEAR"] + \
                data["HEADER"]["DATE"]["MONTH"] +  \
                data["HEADER"]["DATE"]["DAY"] + \
                data["HEADER"]["DATE"]["TIME"]["HH"] + \
                data["HEADER"]["DATE"]["TIME"]["MM"] + "00" 
    # doc.text = file_name + ".xml"
    doc.text = file_name 
    return root, file_name
 
                
def prevision_xml (prev, doc_root, metar_date) :
    """
    Convertit la partie prévision d'une observation
    prev: dictionnaire d'une prévision d'un message METAR/SPECI
    doc_root: racine où doit être inserée la prévision au niveau du fichier XML
    metar_date: date du bulletin (permet de calculer la période de la prévision dans le cas FROM et UNTIL)

    """
    doc = ET.SubElement (doc_root, "iwxxm:trendForecast")
    if prev["TTTTT"] == "NOSIG" :
        doc.set ("nilReason", "http://codes.wmo.int/common/nil/noSignificantChange")
    elif prev["TTTTT"] == "BECMG" or prev["TTTTT"] == "TEMPO" :
        doc1 = ET.SubElement (doc , "iwxxm:MeteorologicalAerodromeTrendForecast")
        doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
        if prev["TTTTT"] == "BECMG" :
            doc1.set("changeIndicator", "BECOMING")
        else :
            doc1.set("changeIndicator","TEMPORARY_FLUCTUATIONS")
        if prev["CAVOK"] :
            doc1.set("cloudAndVisibilityOK", "true")
        else :
            doc1.set("cloudAndVisibilityOK", "false")
        doc2 = ET.SubElement(doc1, "iwxxm:phenomenonTime")
        if prev["TT1"] and prev["TT2"]  :
            doc2 = ET.SubElement(doc2 , "gml:TimePeriod")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc3 = ET.SubElement(doc2,"gml:beginPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG1"],prev["gg1"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc3 = ET.SubElement(doc2,"gml:endPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG2"],prev["gg2"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc2 = ET.SubElement(doc1, "iwxxm:timeIndicator")
            doc2.text = "FROM_UNTIL"

        elif prev["TT1"] == "AT" :
            doc2 = ET.SubElement(doc2 , "gml:TimePeriod")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc3 = ET.SubElement(doc2,"gml:beginPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG1"],prev["gg1"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc3 = ET.SubElement(doc2,"gml:endPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG1"],prev["gg1"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc2 = ET.SubElement(doc1, "iwxxm:timeIndicator")
            doc2.text = "AT"
        elif prev["TT1"] == "FM" :
            doc2 = ET.SubElement(doc2 , "gml:TimePeriod")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc3 = ET.SubElement(doc2,"gml:beginPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG1"],prev["gg1"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc3 = ET.SubElement(doc2,"gml:endPosition")
            year,month,day,hour,minute = get_date_from_str(str(int(metar_date["DAY"])),metar_date["TIME"]["HH"],metar_date["TIME"]["MM"])
            try :
                d = datetime.datetime(  int(year),
                    int(month),
                    int(day), 
                    int(hour), 
                    int(minute),
                    00)
                hours_added = datetime.timedelta(hours = 3)
                future_date_and_time = d + hours_added
                year = future_date_and_time.strftime("%Y")
                month = future_date_and_time.strftime("%m")
                day = future_date_and_time.strftime("%d")
                hour = future_date_and_time.strftime("%H")
                minute = future_date_and_time.strftime("%M")
            except ValueError:
                year,month,day,hour,minute = get_date_from_str(str(int(metar_date["DAY"])+1),str(int(metar_date["TIME"]["HH"]) + 3),prev["gg1"])
            
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc2 = ET.SubElement(doc1, "iwxxm:timeIndicator")
            doc2.text = "FROM"
        elif prev["TT1"] == "TL" :
            doc2 = ET.SubElement(doc2 , "gml:TimePeriod")
            doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
            doc3 = ET.SubElement(doc2,"gml:beginPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],metar_date["TIME"]["HH"],metar_date["TIME"]["MM"])
            doc3.text = year + "-" + month + "-" + day + "T" + hour + ":" + minute + ":00Z"
            doc3 = ET.SubElement(doc2,"gml:endPosition")
            year,month,day,hour,minute = get_date_from_str(metar_date["DAY"],prev["GG1"],prev["gg1"])
            doc3.text = year + "-" + month + "-" +day + "T" + hour + ":" + minute + ":00Z"
            doc2 = ET.SubElement(doc1, "iwxxm:timeIndicator")
            doc2.text = "UNTIL"
        else :
            doc2.set("nilReason", "http://codes.wmo.int/common/nil/missing")
        
        
        if prev["VVVV"] :
            if prev["VVVV"] == "////" :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("xsi:nil", "true")
                doc2.set("uom", "N/A")
                doc2.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
            elif int(prev["VVVV"]) == 9999 :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("uom","m")
                doc2.text = "10000"
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibilityOperator")
                doc2.text = "ABOVE"
            else :
                doc2 = ET.SubElement(doc1, "iwxxm:prevailingVisibility")
                doc2.set("uom","m")
                doc2.text = str(float(prev["VVVV"]))
        
        doc2 = ET.SubElement(doc1, "iwxxm:surfaceWind")
        if prev["VRB"] :
            doc2 = ET.SubElement(doc2, "iwxxm:AerodromeSurfaceWindTrendForecast")
            doc2.set("variableWindDirection", "true")
        else :
            doc2 = ET.SubElement(doc2, "iwxxm:AerodromeSurfaceWindTrendForecast")
            if prev["ddd"] == "///" :
                doc3 = ET.SubElement(doc2, "iwxxm:meanWindDirection")
                doc3.set("xsi:nil", "true")
                doc3.set("uom", "N/A")
                doc3.set("nilReason", "http://codes.wmo.int/common/nil/missing")
            else :
                doc3 = ET.SubElement(doc2, "iwxxm:meanWindDirection")
                doc3.set ("uom", "deg")
                doc3.text = str(float(prev["ddd"]))
        if prev["ff"] and prev["ff"] != "//" :
            doc3 = ET.SubElement(doc2, "iwxxm:meanWindSpeed")
            if prev["unite_vent"] == "MPS" :
                doc3.set ("uom", "m/s")
            if prev["unite_vent"] == "KT" :
                doc3.set ("uom", "[kn_i]")
            doc3.text = str(float(prev["ff"]))
        else :
            doc3 = ET.SubElement(doc2, "iwxxm:meanWindSpeed")
            doc3.set("xsi:nil", "true")
            doc3.set("uom", "N/A")
            doc3.set("nilReason", "http://codes.wmo.int/common/nil/missing")
        
        

        if len(prev["cloud"]) != 0 :
            doc1_cl = ET.SubElement(doc1, "iwxxm:cloud")
            doc2 = ET.SubElement(doc1_cl, "iwxxm:AerodromeCloud")
            for cloud in prev["cloud"] :
                if cloud["NsNsNs"] :
                    doc3 = ET.SubElement(doc2, "iwxxm:layer")
                    doc3 = ET.SubElement(doc3, "iwxxm:CloudLayer")
                    doc4 = ET.SubElement(doc3, "iwxxm:amount")
                    if (cloud["NsNsNs"] == "///") :
                        doc4.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc4.set("xsi:nil","true")
                    else :
                        doc4.set("xlink:href", "http://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome/" + cloud["NsNsNs"])
                        for obj in cloud_density_list :
                            if obj["name"] == cloud["NsNsNs"] :
                                doc4.set("xlink:title",  obj["description"])
                    doc4 = ET.SubElement(doc3, "iwxxm:base")
                    if (cloud["hshshs"] == "///") :
                        doc4.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc4.set("uom", "N/A")
                        doc4.set("xsi:nil", "true")
                    else :
                        doc4.set("uom", "[ft_i]")
                        doc4.text = str (float(cloud["hshshs"]) * 100)
                    if cloud["TCU"] :
                        doc4 = ET.SubElement(doc3, "iwxxm:cloudType")
                        doc4.set("xlink:href", "http://codes.wmo.int/49-2/SigConvectiveCloudType/TCU")
                    if cloud["CB"] :
                        doc4 = ET.SubElement(doc3, "iwxxm:cloudType")
                        doc4.set("xlink:href", "http://codes.wmo.int/49-2/SigConvectiveCloudType/CB")
                elif cloud["VV"] :
                    doc3 = ET.SubElement(doc2, "iwxxm:verticalVisibility")
                    if cloud["VV"] == "///" :
                        doc3.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
                        doc3.set("uom", "N/A")
                        doc3.set("xsi:nil", "true")
                    else :
                        doc3.set("uom", "[ft_i]")
                        doc3.text = str (float(cloud["VV"]) * 100)
                elif cloud["NCD"] :
                    doc1_cl.set ("nilReason","http://codes.wmo.int/common/nil/notDetectedByAutoSystem")
                elif cloud["NSC"] :
                    doc1_cl.set ("nilReason","http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")
                    doc1_cl.set("xsi:nil", "true")

        if prev["NSW"] :
            doc2 = ET.SubElement(doc1, "iwxxm:weather")
            doc2.set("nilReason", "http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")
            doc1_cl.set("xsi:nil", "true")
        else :    
            for phen in prev["phenomen"] :
                doc2 = ET.SubElement(doc1, "iwxxm:weather")
                if phen == "//" : 
                    doc2.set( "nilReason", "http://codes.wmo.int/common/nil/notObservable")
                else :
                    doc2.set("xlink:href", "http://codes.wmo.int/306/4678/" + phen)
