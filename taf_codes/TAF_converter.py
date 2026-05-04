import xml.etree.cElementTree as ET
import uuid
import pandas as pd
from datetime import datetime, timezone
from xml.dom import minidom
from taf_codes.utils import get_MMYYYY, get_validityMMYYYY
from taf_codes.TAF_decoder import TAF_decoder

class TAF_converter:

    def __init__(self):
        #self.icao_list = pd.read_csv('iata-icao.csv')
        self.validPeriod_xlink = ''
        self.cloud_amount_name = {'BKN': 'Broken', 
                                    'FEW': 'Few', 
                                    'OVC': 'Overcast', 
                                    'SCT': 'Scattered'}
        self.weather_name = pd.read_csv('taf_codes/WW_names.csv')
        self.decoder = TAF_decoder()
              
    def convert_TimePeriod(self, beginValidity, endValidity, parent):
        TimePeriod = ET.SubElement(parent, "gml:TimePeriod")
        reference_uuid = str(uuid.uuid1())
        TimePeriod.set("gml:id", "uuid."+ reference_uuid)
        dd1 = beginValidity[0:2]
        hh1 = beginValidity[2:4]
        dd2 = endValidity[0:2]
        hh2 =  endValidity[2:4]
        MM1, YYYY1, MM2, YYYY2 = get_validityMMYYYY(dd1, dd2)
        ET.SubElement(TimePeriod, "gml:beginPosition").text= str(YYYY1) + '-' + str(MM1) + '-' + dd1 + 'T' + hh1+ ':00:00Z'
        ET.SubElement(TimePeriod, "gml:endPosition").text= str(YYYY2) + '-' + str(MM2) + '-' + dd2 + 'T' + hh2+ ':00:00Z'

        if parent == 'validPeriod' or 'cancelledReportValidPeriod':
            self.validPeriod_xlink = reference_uuid

    def convert_prevailingVisibility(self, visibility, parent):

        prevailingVisibility = ET.SubElement(parent, "iwxxm:prevailingVisibility")
        prevailingVisibility.set('uom', 'm') 
        if int(visibility) == 9999:
            prevailingVisibility.text = '10000.0'
            ET.SubElement(parent, "iwxxm:prevailingVisibilityOperator").text = 'ABOVE'
        else:
            prevailingVisibility.text = str(float(visibility))

    def convert_weather(self, weather_info, parent):

        if weather_info != None:
            weather = ET.SubElement(parent, "iwxxm:weather")
            if weather_info == 'NSW':
                weather.set('nilReason',  "http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")
            else:
                for weather_element in weather_info:
                    weather.set('xlink:href', "http://codes.wmo.int/306/4678/" + str(weather_element))
                    weather.set('xlink:title', self.weather_name.loc[self.weather_name['notation'] == str(weather_element),'name'].values[0])   

    def convert_surfaceWind(self, wind, parent):
        
        # in case speed== 100 ==> use P ??????????????
        surfaceWind = ET.SubElement(parent, "iwxxm:surfaceWind")
        AerodromeSurfaceWindForecast = ET.SubElement(surfaceWind, "iwxxm:AerodromeSurfaceWindForecast")
        
        if wind['windDirection'] == 'VRB':
            AerodromeSurfaceWindForecast.set('variableWindDirection', 'true')
        
        else:
            AerodromeSurfaceWindForecast.set('variableWindDirection', 'false')
            meanWindDirection = ET.SubElement(AerodromeSurfaceWindForecast, "iwxxm:meanWindDirection")
            meanWindDirection.set('uom', 'deg')
            meanWindDirection.text = str(float(wind['windDirection']))

        meanWindSpeed = ET.SubElement(AerodromeSurfaceWindForecast, "iwxxm:meanWindSpeed")
        if wind['windSpeedUnit'] == 'KT':
            unit = "[kn_i]"
        elif wind['windSpeedUnit'] == 'MPS':
            unit = "m/s"
        meanWindSpeed.set('uom', unit)
        meanWindSpeed.text = str(float(wind['windSpeed']))

        if wind['gustSpeed']:
            windGustSpeed = ET.SubElement(AerodromeSurfaceWindForecast, "iwxxm:windGustSpeed")
            windGustSpeed.text = str(float(wind['gustSpeed']))
            windGustSpeed.set('uom', unit)            

    def convert_cloud(self, infos, parent):

        cloud = ET.SubElement(parent, "iwxxm:cloud")
        if infos['nsc'] == True:
            cloud.set('nilReason', "http://codes.wmo.int/common/nil/nothingOfOperationalSignificance")

        else:   
            if infos['verticalVisibility'] != None:
                AerodromeCloudForecast = ET.SubElement(cloud, "iwxxm:AerodromeCloudForecast")
                AerodromeCloudForecast.set("gml:id", "uuid."+ str(uuid.uuid1()))
                verticalVisibility = ET.SubElement(AerodromeCloudForecast, "iwxxm:verticalVisibility")
                verticalVisibility.set('uom', '[ft_i]')
                verticalVisibility.text = str(float(infos[2:4]) * 100)

            elif len(infos["cloud"]) > 0 :   
                AerodromeCloudForecast = ET.SubElement(cloud, "iwxxm:AerodromeCloudForecast")
                AerodromeCloudForecast.set("gml:id", "uuid."+ str(uuid.uuid1()))
                
                for cloud_element in infos['cloud']:
                    layer = ET.SubElement(AerodromeCloudForecast, "iwxxm:layer")
                    CloudLayer = ET.SubElement(layer, "iwxxm:CloudLayer")
                    iwxxm_amount = ET.SubElement(CloudLayer, "iwxxm:amount")
                    iwxxm_amount.set('xlink:href', "http://codes.wmo.int/49-2/CloudAmountReportedAtAerodrome/"+cloud_element['amount'])
                    iwxxm_amount.set('xlink:title', self.cloud_amount_name[cloud_element['amount']])
                    base = ET.SubElement(CloudLayer, "iwxxm:base")

                    base.set('uom', 'm') #base.set('uom', '[ft_i]')
                    base.text =  str(float(cloud_element['base']) * 30) #base.text =  str(float(cloud_element['base']) * 10)

                    if cloud_element['cloudType']:
                        cloudType = ET.SubElement(CloudLayer, "iwxxm:cloudType")
                        cloudType.set('xlink:href', "http://codes.wmo.int/49-2/SigConvectiveCloudType/"+cloud_element['cloudType'])

    def convert_temperatures(self, tempMAX, tempMIN, parent):

        temperature = ET.SubElement(parent, "iwxxm:temperature")
        AerodromeAirTemperatureForecast = ET.SubElement(temperature, "iwxxm:AerodromeAirTemperatureForecast")
        
        maximumAirTemperature = ET.SubElement(AerodromeAirTemperatureForecast, "iwxxm:maximumAirTemperature")
        maximumAirTemperature.set('uom', 'Cel')
        maximumAirTemperature.text = tempMAX['mince'] + str(float(tempMAX['value']))
        maximumAirTemperatureTime = ET.SubElement(AerodromeAirTemperatureForecast, "iwxxm:maximumAirTemperatureTime")
        TimeInstant = ET.SubElement(maximumAirTemperatureTime, 'gml:TimeInstant')
        TimeInstant.set("gml:id", "uuid."+ str(uuid.uuid1()))
        
        dd = tempMAX['time'][0:2]
        hh = tempMAX['time'][2:4] 
        MM, YYYY = get_MMYYYY(dd)
        ET.SubElement(TimeInstant, 'gml:timePosition').text =  str(YYYY) + '-' + str(MM) + '-' + dd + 'T' + hh+ ':00:00Z'

        minimumAirTemperature = ET.SubElement(AerodromeAirTemperatureForecast, "iwxxm:minimumAirTemperature")
        minimumAirTemperature.set('uom', 'Cel')
        minimumAirTemperature.text = tempMIN['mince'] + str(float(tempMIN['value']))
        minimumAirTemperatureTime = ET.SubElement(AerodromeAirTemperatureForecast, "iwxxm:minimumAirTemperatureTime")
        TimeInstant = ET.SubElement(minimumAirTemperatureTime, 'gml:TimeInstant')
        TimeInstant.set("gml:id", "uuid."+ str(uuid.uuid1()))
        
        dd = tempMIN['time'][0:2]
        hh = tempMIN['time'][2:4] 
        MM, YYYY = get_MMYYYY(dd)
        ET.SubElement(TimeInstant, 'gml:timePosition').text = str(YYYY) + '-' + str(MM) + '-' + dd + 'T' + hh+ ':00:00Z'

    def set_changeIndicator(self, changeIndicator, parent):
         
        if changeIndicator == 'BECMG':
            parent.set('changeIndicator','BECOMING' )

        elif changeIndicator == 'TEMPO':
            parent.set('changeIndicator', 'TEMPORARY_FLUCTUATIONS')

        elif changeIndicator == 'FM':
            parent.set('changeIndicator', 'FROM' )

        elif changeIndicator == 'PROB30':
            parent.set('changeIndicator', 'PROBABILITY_30')

        elif changeIndicator == 'PROB40':
            parent.set('changeIndicator', 'PROBABILITY_40')

        elif changeIndicator == 'PROB30 TEMPO':
            parent.set('changeIndicator', 'PROBABILITY_30_TEMPORARY_FLUCTUATIONS')

        elif changeIndicator == 'PROB40 TEMPO':
            parent.set('changeIndicator', 'PROBABILITY_40_TEMPORARY_FLUCTUATIONS')             
         
    def convert_MeteorologicalAerodromeForecast(self, infos, parent, parentType):

        MeteorologicalAerodromeForecast = ET.SubElement(parent, "iwxxm:MeteorologicalAerodromeForecast")
        MeteorologicalAerodromeForecast.set("gml:id", "uuid."+ str(uuid.uuid1()))
        
        if parentType == 'change':
            self.set_changeIndicator(infos['changeIndicator'], MeteorologicalAerodromeForecast)

            phenomenonTime = ET.SubElement(MeteorologicalAerodromeForecast, "iwxxm:phenomenonTime")
            self.convert_TimePeriod(infos['beginValidity'], infos['endValidity'], phenomenonTime)
            
        elif parentType == 'base':
            ET.SubElement(MeteorologicalAerodromeForecast, "iwxxm:phenomenonTime").set('xlink:href', '#uuid.'+ self.validPeriod_xlink)        
        
        MeteorologicalAerodromeForecast.set('cloudAndVisibilityOK', infos['cavok'])
    
        if 'visibility' in infos and infos['visibility']:
            self.convert_prevailingVisibility(infos['visibility'], MeteorologicalAerodromeForecast)
        if 'wind' in infos:
            self.convert_surfaceWind(infos['wind'], MeteorologicalAerodromeForecast)    
        if 'weather' in infos:
            self.convert_weather(infos['weather'], MeteorologicalAerodromeForecast)
        if 'nsc' in infos:
            self.convert_cloud(infos, MeteorologicalAerodromeForecast)
        if 'tempMAX' and 'tempMIN' in infos:
            self.convert_temperatures(infos['tempMAX'], infos['tempMIN'], MeteorologicalAerodromeForecast)
    
    def set_reportStatus(self, status):
        if status == 'TAF ':
            return 'NORMAL'
        elif status == 'TAF AMD ':
            return 'AMENDEMENT'
        elif status == 'TAF COR ':
            return 'CORRECTION'

    def tac_to_iwxxm(self, infos, bulletin_id, parent):

        translatedBulletinReceptionTime = datetime.now(timezone.utc).isoformat("T", timespec="milliseconds").replace('+00:00', 'Z')

        meteorologicalInformation = ET.SubElement(parent, "collect:meteorologicalInformation")
        
        iwxxmTAF = ET.SubElement(meteorologicalInformation, "iwxxm:TAF")
        iwxxmTAF.set("xmlns:iwxxm", "http://icao.int/iwxxm/3.0") 
        iwxxmTAF.set("xmlns:gss", "http://www.isotc211.org/2005/gss") 
        iwxxmTAF.set("xmlns:gsr", "http://www.isotc211.org/2005/gsr") 
        iwxxmTAF.set("xmlns:gts", "http://www.isotc211.org/2005/gts") 
        iwxxmTAF.set("xmlns:gml", "http://www.opengis.net/gml/3.2") 
        iwxxmTAF.set("xmlns:opm", "http://def.wmo.int/opm/2013") 
        iwxxmTAF.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance") 
        iwxxmTAF.set("xmlns:aixm", "http://www.aixm.aero/schema/5.1.1") 
        iwxxmTAF.set("xmlns:metce", "http://def.wmo.int/metce/2013") 
        iwxxmTAF.set("xmlns:gco", "http://www.isotc211.org/2005/gco") 
        iwxxmTAF.set("xmlns:om", "http://www.opengis.net/om/2.0") 
        iwxxmTAF.set("xmlns:gmd", "http://www.isotc211.org/2005/gmd") 
        iwxxmTAF.set("xmlns:xlink", "http://www.w3.org/1999/xlink") 
        iwxxmTAF.set("reportStatus", self.set_reportStatus(infos['reportStatus'])) #'NORMAL' 'AMENDEMENT', 'CORRECTION'
        iwxxmTAF.set("permissibleUsage", "OPERATIONAL") #'OPERATIONAL', 'NON-OPERATIONAL'
        iwxxmTAF.set("translatedBulletinID", bulletin_id) #TTAAiiCCCYYGGgg
        iwxxmTAF.set("translatedBulletinReceptionTime", translatedBulletinReceptionTime ) 
        iwxxmTAF.set("translationCentreDesignator", "DAMM")
        iwxxmTAF.set("translationCentreName", "ALGER") 
        iwxxmTAF.set("gml:id", "uuid."+ str(uuid.uuid1()))
        
        '''issue time'''
        issueTime = ET.SubElement(iwxxmTAF, "iwxxm:issueTime")
        TimeInstant = ET.SubElement(issueTime, "gml:TimeInstant")
        TimeInstant.set("gml:id", "uuid."+ str(uuid.uuid1()))
        dd = infos['issue_time'][0:2]
        hh = infos['issue_time'][2:4]
        mm = infos['issue_time'][4:6]
        MM, YYYY = get_MMYYYY(dd)
        ET.SubElement(TimeInstant, "gml:timePosition").text = str(YYYY) + '-' + str(MM) + '-' + dd + 'T' + hh+ ':' + mm +':00Z'

        '''aerodrome'''
        aerodrome = ET.SubElement(iwxxmTAF, "iwxxm:aerodrome")
        AirportHeliport = ET.SubElement(aerodrome, "aixm:AirportHeliport")
        AirportHeliport.set('gml:id', "uuid."+ str(uuid.uuid1()))
        
        timeSlice = ET.SubElement(AirportHeliport, "aixm:timeSlice")
        AirportHeliportTimeSlice = ET.SubElement(timeSlice, "aixm:AirportHeliportTimeSlice")
        AirportHeliportTimeSlice.set('gml:id', "uuid."+ str(uuid.uuid1()))
        ET.SubElement(AirportHeliportTimeSlice, "gml:validTime")
        ET.SubElement(AirportHeliportTimeSlice, "aixm:interpretation").text = 'SNAPSHOT' #'BASELINE', 'SNAPSHOT', 'PERMDELTA', 'TEMPDELTA'
        #ET.SubElement(AirportHeliportTimeSlice, "aixm:designator").text = infos['cccc']
        #ET.SubElement(AirportHeliportTimeSlice, "aixm:name").text = self.icao_list.loc[self.icao_list['icao'] == infos['cccc'][0:4],'region_name'].values[0]
        ET.SubElement(AirportHeliportTimeSlice, "aixm:locationIndicatorICAO").text = infos['cccc']

        if infos["nil"]:
            ET.SubElement(iwxxmTAF, "iwxxm:baseForecast", 
                nilReason="http://codes.wmo.int/common/nil/missing") 

        elif infos["cnl"]:
            cancelledReportValidPeriod = ET.SubElement(iwxxmTAF, "iwxxm:cancelledReportValidPeriod")
            self.convert_TimePeriod(infos['beginValidity'], infos['endValidity'], cancelledReportValidPeriod)
            iwxxmTAF.set("isCancelReport", "true") #true if cnl, does't exist otehrwise
        else:
            '''valid period'''        
            validPeriod = ET.SubElement(iwxxmTAF, "iwxxm:validPeriod")
            self.convert_TimePeriod(infos['beginValidity'], infos['endValidity'], validPeriod)
            
            '''base forecast'''
            baseForecast = ET.SubElement(iwxxmTAF, "iwxxm:baseForecast")
            self.convert_MeteorologicalAerodromeForecast(infos, baseForecast, 'base')

            '''change forecast'''
            if 'change' in infos:
                for change_infos in infos['change']:
                    changeForecast = ET.SubElement(iwxxmTAF, "iwxxm:changeForecast")
                    self.convert_MeteorologicalAerodromeForecast(change_infos, changeForecast, 'change')
        
        iwxxmTAF.set("translationTime", datetime.now(timezone.utc).isoformat("T", timespec="milliseconds").replace('+00:00', 'Z')) 

    def convert_compile_bulletin(self, bulletin_id, messages, file_name, header_compilation):

        '''header'''
        MeteorologicalBulletin = ET.Element("collect:MeteorologicalBulletin")
        MeteorologicalBulletin.set("gml:id", "uuid."+ str(uuid.uuid1()))
        MeteorologicalBulletin.set("xsi:schemaLocation", "http://def.wmo.int/collect/2014 http://schemas.wmo.int/collect/1.2/collect.xsd http://icao.int/iwxxm/3.0 http://schemas.wmo.int/iwxxm/3.0.0/iwxxm.xsd ")
        MeteorologicalBulletin.set("xmlns:iwxxm", "http://icao.int/iwxxm/3.0")
        MeteorologicalBulletin.set("xmlns:gss", "http://www.isotc211.org/2005/gss")
        MeteorologicalBulletin.set("xmlns:gsr", "http://www.isotc211.org/2005/gsr")
        MeteorologicalBulletin.set("xmlns:gts", "http://www.isotc211.org/2005/gts")
        MeteorologicalBulletin.set("xmlns:gml", "http://www.opengis.net/gml/3.2")
        MeteorologicalBulletin.set("xmlns:opm", "http://def.wmo.int/opm/2013")
        MeteorologicalBulletin.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")
        MeteorologicalBulletin.set("xmlns:aixm", "http://www.aixm.aero/schema/5.1.1")
        MeteorologicalBulletin.set("xmlns:metce", "http://def.wmo.int/metce/2013") 
        MeteorologicalBulletin.set("xmlns:gco", "http://www.isotc211.org/2005/gco") 
        MeteorologicalBulletin.set("xmlns:collect", "http://def.wmo.int/collect/2014")
        MeteorologicalBulletin.set("xmlns:om", "http://www.opengis.net/om/2.0") 
        MeteorologicalBulletin.set("xmlns:gmd", "http://www.isotc211.org/2005/gmd") 
        MeteorologicalBulletin.set("xmlns:xlink", "http://www.w3.org/1999/xlink")

        for message in messages:
            infos = self.decoder.decode_TAF_msg(message)# message['fields']
            self.tac_to_iwxxm(infos['fields'] , bulletin_id, MeteorologicalBulletin)

        '''footer'''
        MM, YYYY = get_MMYYYY(bulletin_id[10:12])
        ET.SubElement(MeteorologicalBulletin, "collect:bulletinIdentifier").text = "A_L" \
                            + bulletin_id[1:] + "_C_" + bulletin_id[6:10] + "_"+ str(YYYY) + \
                                str(MM) + bulletin_id[10:16] +"00" 
        tree = ET.ElementTree(MeteorologicalBulletin)
                
        tree.write(file_name)

        #formatting xml file: pretty print xml
        
        xmlstr = minidom.parseString(
            ET.tostring(MeteorologicalBulletin)).toprettyxml(indent="   ").replace('<?xml version="1.0" ?>', '<?xml version="1.0" encoding="utf-8" standalone="yes"?>')
        #print(file_name)
        with open(file_name, "w") as f:
            f.write(header_compilation + "\r\r\n")
            f.write(xmlstr)