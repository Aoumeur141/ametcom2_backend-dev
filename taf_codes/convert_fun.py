import datetime
import xml.etree.cElementTree as ET
import xml.dom.minidom
import uuid
import pandas as pd
from taf_codes.utils import get_MMYYYY, get_validityMMYYYY


cloud_amount = {    
    'BKN': 'Broken', 
    'FEW': 'Few', 
    'OVC': 'Overcast', 
    'SCT': 'Scattered'
}

def convert_message_taf(data, entete, root) :
    bulletin_id = entete['T1T2']+entete['A1A2']+entete['ii']+entete['CCCC']+entete['YY']+entete['GG']+entete['gg']
    time_begin_convert_taf = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    doc_root = ET.SubElement(root, "collect:meteorologicalInformation")
    doc_root = ET.SubElement(doc_root, "iwxxm:TAF")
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

    #'NORMAL' 'AMENDEMENT', 'CORRECTION'
    if data['AMD'] or data['CNL'] :
        reportStatus = 'AMENDEMENT'
    elif data['COR'] :
        reportStatus = 'CORRECTION'
    else : 
        reportStatus = 'NORMAL'
    doc_root.set("reportStatus", reportStatus) 
    doc_root.set("permissibleUsage", "OPERATIONAL") #'OPERATIONAL', 'NON-OPERATIONAL'
    doc_root.set("translatedBulletinID", bulletin_id) #TTAAiiCCCYYGGgg
    doc_root.set("translatedBulletinReceptionTime", time_begin_convert_taf +"Z") 
    doc_root.set("translationCentreDesignator", "DAMM")
    doc_root.set("translationCentreName", "ALGER") 
    doc_root.set("gml:id", "uuid."+ str(uuid.uuid1()))


    doc = ET.SubElement(doc_root, "iwxxm:issueTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    mm, yyyy = get_MMYYYY(data['YYGGgg'][:2])
    doc.text =  str(yyyy) + "-" + str(mm) + "-" + data['YYGGgg'][:2] + "T" +\
                data['YYGGgg'][2:4] + ":" + data['YYGGgg'][4:6] + ":00Z"
    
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
    doc1.text = data["cccc"]

    if data["NIL"]:
        doc = ET.SubElement (doc_root, "iwxxm:baseForecast")
        doc.set("nilReason", "http://codes.wmo.int/common/nil/missing")
    elif data['CNL'] :
        doc = ET.SubElement(doc_root, "iwxxm:cancelledReportValidPeriod")
        doc1 = ET.SubElement(doc, "gml:TimePeriod")
        reference_uuid = str(uuid.uuid1())
        doc1.set("gml:id", "uuid."+ reference_uuid)
        dd1 = data['Y1Y1G1G1'][:2]
        hh1 = data['Y1Y1G1G1'][2:]
        dd2 = data['Y2Y2G2G2'][:2]
        hh2 =  data['Y2Y2G2G2'][2:]
        mm1, yyyy1, mm2, yyyy2 = get_validityMMYYYY(dd1, dd2)
        if hh2 == '24' :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=0, minute=0, microsecond=0) + datetime.timedelta(days=1)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        else :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=int(hh2), minute=0, microsecond=0)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        doc2 = ET.SubElement(doc1, "gml:beginPosition").text= str(yyyy1) + '-' + str(mm1) + '-' + dd1 + 'T' + hh1+ ':00:00Z'
        doc2 = ET.SubElement(doc1, "gml:endPosition").text= endPosition
        validPeriod_xlink = reference_uuid
        doc_root.set("isCancelReport", "true")
    else :
        doc = ET.SubElement(doc_root, "iwxxm:validPeriod")
        doc1 = ET.SubElement(doc, "gml:TimePeriod")
        reference_uuid = str(uuid.uuid1())
        doc1.set("gml:id", "uuid."+ reference_uuid)
        dd1 = data['Y1Y1G1G1'][:2]
        hh1 = data['Y1Y1G1G1'][2:]
        dd2 = data['Y2Y2G2G2'][:2]
        hh2 =  data['Y2Y2G2G2'][2:]
        mm1, yyyy1, mm2, yyyy2 = get_validityMMYYYY(dd1, dd2)
        if hh2 == '24' :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=0, minute=0, microsecond=0) + datetime.timedelta(days=1)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        else :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=int(hh2), minute=0, microsecond=0)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        doc2 = ET.SubElement(doc1, "gml:beginPosition").text= str(yyyy1) + '-' + str(mm1) + '-' + dd1 + 'T' + hh1+ ':00:00Z'
        doc2 = ET.SubElement(doc1, "gml:endPosition").text= endPosition
        validPeriod_xlink = reference_uuid

        doc = ET.SubElement(doc_root, "iwxxm:baseForecast")
        convert_MeteorologicalAerodromeForecast(data, doc, 'base',data['Y2Y2G2G2'], validPeriod_xlink)

       
        for tend in data['tendance'] :
            doc = ET.SubElement(doc_root, "iwxxm:changeForecast")
            convert_MeteorologicalAerodromeForecast(tend, doc, 'change', data['Y2Y2G2G2'], validPeriod_xlink )

    time_end_convert_taf = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    doc_root.set("translationTime", time_end_convert_taf + 'Z')
    



def convert_MeteorologicalAerodromeForecast(data, doc_parent, type_forecast, y2y2g2g2, validPeriod_xlink) :
    doc = ET.SubElement(doc_parent, "iwxxm:MeteorologicalAerodromeForecast")
    doc.set("gml:id", "uuid."+ str(uuid.uuid1()))

    if type_forecast == 'change' :
        changeIndicator = ''
        if data['TTTTT'] and data['TTTTT'] == 'BECMG' and not data['PROB']:
            changeIndicator = 'BECOMING'

        elif data['TTTTT'] and data['TTTTT'] == 'TEMPO' and not data['PROB']:
            changeIndicator =  'TEMPORARY_FLUCTUATIONS'

        elif data['TTYYGGgg']:
            changeIndicator =  'FROM'

        elif data['PROB'] and data['PROB'] == 'PROB30' and not data['TTTTT']:
            changeIndicator = 'PROBABILITY_30'

        elif data['PROB'] and data['PROB'] == 'PROB40' and not data['TTTTT']:
            changeIndicator = 'PROBABILITY_40'

        elif data['PROB'] and data['PROB'] == 'PROB30' and data['TTTTT'] and data['TTTTT'] == 'TEMPO':
            changeIndicator = 'PROBABILITY_30_TEMPORARY_FLUCTUATIONS'

        elif data['PROB'] and data['PROB'] == 'PROB40' and data['TTTTT'] and data['TTTTT'] == 'TEMPO':
            changeIndicator = 'PROBABILITY_40_TEMPORARY_FLUCTUATIONS'
        doc.set('changeIndicator',changeIndicator )
        doc1 = ET.SubElement(doc, "iwxxm:phenomenonTime")


        doc2 = ET.SubElement(doc1, "gml:TimePeriod")
        reference_uuid = str(uuid.uuid1())
        doc2.set("gml:id", "uuid."+ reference_uuid)
        if data['TTYYGGgg'] :
            dd1 = data['TTYYGGgg'][2:4]
            hh1 = data['TTYYGGgg'][4:6]
            dd2 = y2y2g2g2[:2]
            hh2 =  y2y2g2g2[2:]
        else :
            dd1 = data['YYGG'][:2]
            hh1 = data['YYGG'][2:]
            dd2 = data['YeYeGeGe'][:2]
            hh2 =  data['YeYeGeGe'][2:]
        mm1, yyyy1, mm2, yyyy2 = get_validityMMYYYY(dd1, dd2)
        if hh2 == '24' :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=0, minute=0, microsecond=0) + datetime.timedelta(days=1)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        else :
            end_time = datetime.datetime(year=yyyy2, month=mm2, day=int(dd2), hour=int(hh2), minute=0, microsecond=0)
            endPosition = end_time.strftime("%Y-%m-%dT%H:%M:%S") + 'Z'
        doc3 = ET.SubElement(doc2, "gml:beginPosition").text= str(yyyy1) + '-' + str(mm1) + '-' + dd1 + 'T' + hh1+ ':00:00Z'
        doc3 = ET.SubElement(doc2, "gml:endPosition").text= endPosition
        #validPeriod_xlink = reference_uuid
    else :
        doc1 = ET.SubElement(doc, "iwxxm:phenomenonTime")
        doc1.set('xlink:href', '#uuid.'+ validPeriod_xlink)    

    if data['cavok'] :    
        cavok = 'true'
    else : 
        cavok = 'false'

    doc.set('cloudAndVisibilityOK', cavok)
    if data['VVVV'] :
        doc1 = ET.SubElement(doc, "iwxxm:prevailingVisibility")
        if data['VVVV'] == '9999':
            doc1.set('uom', 'm')
            doc1.text = '10000.0'
            doc1 = ET.SubElement(doc, "iwxxm:prevailingVisibilityOperator")
            doc1.text = 'ABOVE'
        elif '/' not in data['VVVV'] :
            doc1.set('uom', 'm')
            doc1.text = str(float(data['VVVV']))
        else :
            doc1.set("xsi:nil", "true")
            doc1.set("uom", "N/A")
            doc1.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")

    if data['ddd'] :
        doc1 = ET.SubElement(doc, "iwxxm:surfaceWind")
        doc1 = ET.SubElement(doc1, "iwxxm:AerodromeSurfaceWindForecast")
        if data['ddd'] == 'VRB' :
            doc1.set('variableWindDirection', 'true')
        else :
            doc1.set('variableWindDirection', 'false')
            doc2 = ET.SubElement(doc1, "iwxxm:meanWindDirection")
            if '/' in data['ddd'] :
                doc2.set("xsi:nil", "true")
                doc2.set("uom", "N/A")
                doc2.set("nilReason", "http://codes.wmo.int/common/nil/notObservable")
            else :
                doc2.set('uom', 'deg')
                doc2.text = str(float(data['ddd']))
        
        doc2 = ET.SubElement(doc1, "iwxxm:meanWindSpeed")
        if data['uniteVent'] == 'KT' :
            doc2.set('uom', "[kn_i]")
        else :
            doc2.set('uom', "m/s")
        if '/' not in data['ff'] :
            if 'P' in data['ff'] :
                doc2.text = str(float(data['ff'][1:]))
            else :
                doc2.text = str(float(data['ff']))
        
        if data['fmfm'] and '/' not in data['fmfm'] :
            doc2= ET.SubElement(doc1, "iwxxm:windGustSpeed")
            doc2.text = str(float(data['fmfm']))
            if data['uniteVent'] == 'KT' :
                doc2.set('uom', "[kn_i]")
            else :
                doc2.set('uom', "m/s")
    
    if 'nsw' in data and data['nsw'] :
        doc1 = ET.SubElement(doc, "iwxxm:weather")
        doc1.set('nilReason',  "http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")

    if data['ww'] :
        doc1 = ET.SubElement(doc, "iwxxm:weather")
        for ww in data['ww'] :
            phenomenas = pd.read_csv('taf_codes/WW_names.csv')
            # phenomenas = pd.read_csv('./WW_names.csv')
            doc1.set('xlink:href', "http://codes.wmo.int/306/4678/" + ww)
            doc1.set('xlink:title', phenomenas.loc[phenomenas['notation'] == ww,'name'].values[0])
    
    if data['cloud'] :
        AerodromeCloudForecast = False
        doc1 = ET.SubElement(doc, "iwxxm:cloud")
        for cl in data['cloud'] :
            if cl['NSC'] :
                doc1.set('nilReason', "http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")
            elif cl['VV'] and '/' not in cl['VV']:
                doc2 = ET.SubElement(doc1, "iwxxm:AerodromeCloudForecast")
                doc2.set("gml:id", "uuid."+ str(uuid.uuid1()))
                doc3 = ET.SubElement(doc2, "iwxxm:verticalVisibility")
                doc3.set('uom', '[ft_i]')
                doc3.text = str(float(cl['VV']) * 100)
            else :
                if '/' not in cl['hshshs'] and '/' not in cl['NsNsNs'] :
                    if not AerodromeCloudForecast :
                        doc2 = ET.SubElement(doc1, "iwxxm:AerodromeCloudForecast")
                        doc2.set("gml:id", "uuid."+ str(uuid.uuid1()))
                        AerodromeCloudForecast = True
                    
                    doc3 = ET.SubElement(doc2, "iwxxm:layer")
                    doc4 = ET.SubElement(doc3, "iwxxm:CloudLayer")
                    iwxxm_amount = ET.SubElement(doc4, "iwxxm:amount")
                    iwxxm_amount.set('xlink:href', "http://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome/"+cl['NsNsNs'])
                    iwxxm_amount.set('xlink:title', cloud_amount[cl['NsNsNs']])
                    base = ET.SubElement(doc4, "iwxxm:base")
                    base.set('uom', 'm')
                    base.text =  str(float(cl['hshshs']) * 30)
                    if cl['CB'] or cl['TCU']:
                        doc5 = ET.SubElement(doc4, "iwxxm:cloudType")
                        if cl['CB'] :
                            cloudType = 'CB'
                        else :
                            cloudType = 'TCU'
                        doc5.set('xlink:href', "http://codes.wmo.int/49-2/SigConvectiveCloudType/"+cloudType)

    if 'txtftf' in data and data['txtftf'] and '/' not in data['txtftf'] and '/' not in data['tntftf']  :
        doc1 = ET.SubElement(doc, "iwxxm:temperature")
        doc1 = ET.SubElement(doc1, "iwxxm:AerodromeAirTemperatureForecast" )

        doc2 = ET.SubElement(doc1, "iwxxm:maximumAirTemperature")
        doc2.set('uom', 'Cel')
        doc2.text = str(float(data['txtftf'].replace('M','-')))
        maximumAirTemperatureTime = ET.SubElement(doc1, "iwxxm:maximumAirTemperatureTime")
        doc2 = ET.SubElement(maximumAirTemperatureTime, 'gml:TimeInstant')
        doc2.set("gml:id", "uuid."+ str(uuid.uuid1()))
        mm, yyyy = get_MMYYYY(data['txyfyfgfgf'][:2])
        ET.SubElement(doc2, 'gml:timePosition').text =  str(yyyy) + '-' + str(mm) + '-' + data['txyfyfgfgf'][:2] + 'T' + data['txyfyfgfgf'][2:]+ ':00:00Z'

        doc2 = ET.SubElement(doc1, "iwxxm:minimumAirTemperature")
        doc2.set('uom', 'Cel')
        doc2.text = str(float(data['tntftf'].replace('M','-')))
        minimumAirTemperatureTime = ET.SubElement(doc1, "iwxxm:minimumAirTemperature")
        doc2 = ET.SubElement(minimumAirTemperatureTime, 'gml:TimeInstant')
        doc2.set("gml:id", "uuid."+ str(uuid.uuid1()))
        mm, yyyy = get_MMYYYY(data['txyfyfgfgf'][:2])
        ET.SubElement(doc2, 'gml:timePosition').text =  str(yyyy) + '-' + str(mm) + '-' + data['tnyfyfgfgf'][:2] + 'T' + data['tnyfyfgfgf'][2:]+ ':00:00Z'
        

def convert_compile_bulletin(data) :
    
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

    for message in data["messages"] :
        doc_root = convert_message_taf(message, data["entete"], root)
    
    mm, yyyy = get_MMYYYY(data['entete']['YY'])
    doc = ET.SubElement(root,"collect:bulletinIdentifier")
    file_name = "A_L" + \
                data["entete"]["T1T2"][1]+ \
                data["entete"]["A1A2"]+ \
                data["entete"]["ii"]+ \
                data["entete"]["CCCC"]+ \
                data["entete"]["YY"]+ \
                data["entete"]["GG"]+ \
                data["entete"]["gg"]+ \
                "_C_" + \
                data["entete"]["CCCC"] + "_" + \
                str(yyyy)+ \
                str(mm) +  \
                data["entete"]["YY"] + \
                data["entete"]["GG"] + \
                data["entete"]["gg"] + "00" 
    # doc.text = file_name + ".xml"
    doc.text = file_name 
    return root, file_name

def convertCompilationTAF(data, output_file_folder_path, header_compilation) :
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





