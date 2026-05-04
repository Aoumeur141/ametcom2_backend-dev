import re
import pandas as pd

from datetime import datetime, timezone, timedelta

from taf_codes.utils import get_MMYYYY, get_validityMMYYYY
from  taf_codes.TAF_decoder import TAF_decoder
from calendar import monthrange

class TAF_errors_detector:

    def __init__(self, TAF_type):

        #self.cccc_DA = pd.read_csv('taf_codes/cccc_DA__.csv')
        self.WW_names = pd.read_csv('taf_codes/WW_names.csv')
        #self.origin = origin # 'ALG' if msg are generated in ALGERIA
        self.TAF_type = TAF_type # FT or FC, this info should be extracted from bulletin id

        self.descript = r"(MI|BC|PR|DR|BL|SH|TS|FZ)"
        self.precipitation = self.descript + r"(DZ|RA|SN|SG|PL|GR|GS)+"
        self.darkening = r"(BR|FG|FU|VA|DU|SA|HZ)+"
        self.others = r"(PO|SQ|FC|SS|DS)+"

    def check_issue_time(self, YYYY, MM, dd, hh, mm, TAF_type, bulletin_date = None):
        
        #current_datetime = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        if bulletin_date:
            current_datetime = bulletin_date.replace(tzinfo=None, microsecond=0)
        else : 
            current_datetime = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)

        issue_datetime = datetime(int(YYYY), int(MM), int(dd), int(hh), int(mm))

        diff = issue_datetime - current_datetime 
        diff_minutes = diff.seconds / 60 # float? 

        if TAF_type == 'FC':
            if diff_minutes > - 360 and diff_minutes < 240:
                return True
            else:
                return False

        elif TAF_type == 'FT':
            if diff_minutes > - 840 and diff_minutes < 720:
                return True
            else:
                return False

    def detect_issue_time_errors(self, issue_time,bulletin_date = None):

        errors = []
        
        # datetime is valid ?
        day, hour, minutes = issue_time[0:2], issue_time[2:4], issue_time[4:6]

        MM, YYYY = get_MMYYYY(day, bulletin_date)
        num_days = monthrange(YYYY, MM)[1] 
        
        if  int(day) > 0 and int(day) <= num_days and int (hour) <= 23 and int(minutes) <= 59:

            validity_issue_time = self.check_issue_time(YYYY, MM, day, hour, minutes, self.TAF_type,bulletin_date)
            if validity_issue_time == False:
                errors.append("issue_time est invalide")

        else:

            if int(day) == 0 or not int(day) <= num_days:
               errors.append("issue_time YY n'est pas valide, il doit etre compris entre 01 et "+ str(num_days))

            if not int (hour) <= 23:
               errors.append("issue_time GG n'est pas valide, il doit etre compris entre 00 et 23")   
            
            if not int(minutes) <= 59:
               errors.append("issue_time gg n'est pas valide, il doit etre compris entre 00 et 59")           

        return errors                

    def check_validity(self, YYYY1, MM1, YY1, GG1, YYYY2, MM2, YY2 , GG2, TAF_type,bulletin_date = None):

        # check if YY1/GG1 gives a valid datetime
        # check if YY2/GG2 gives a valid datetime
        # check validity timers
        errors = []

        #current_datetime = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        if bulletin_date :
            current_datetime = bulletin_date.replace(tzinfo=None, microsecond=0)
        else :
            current_datetime = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)

        beginvalidity_datetime = datetime(int(YYYY1), int(MM1), int(YY1), int(GG1))
        try:
            endvalidity_datetime = datetime(int(YYYY2), int(MM2), int(YY2), int(GG2))
        except ValueError:
            endvalidity_datetime = datetime(int(YYYY2), int(MM2), int(YY2), int(GG2)-1)
            endvalidity_datetime += timedelta(hours=1)

        period = endvalidity_datetime - beginvalidity_datetime 
        period_minutes = period.seconds / 60          

        if beginvalidity_datetime >= current_datetime :
            start = beginvalidity_datetime - current_datetime
        else :
            start = current_datetime - beginvalidity_datetime
        start_minutes = start.seconds / 60  

        
        if (endvalidity_datetime - current_datetime).seconds / 60 < 0: # endvalidity > current_time
            errors.append("La fin de la période de validité est antérieure à l'heure actuelle")

        if TAF_type == 'FC':
            if period_minutes > 720 : # FC: endvalidity - beginvalidity < 720   
                errors.append("La periode de validite d'un message TAF court a depassé 12h = 720 min")
            
            if start_minutes > 360: # FC: current_time - beginvalidity < 360
                errors.append("Le début de la période de validité a depassé les 6 heures permises.")

        elif TAF_type == 'FT':
            if period_minutes > 1800 :# FT: endvalidity - beginvalidity < 1800  
                errors.append("La periode de validite d'un message TAF long a depassé 30h = 1800 min")     
            
            if start_minutes > 720: # FT: current_time - beginvalidity < 720
                errors.append("Le début de la période de validité a depassé les 12 heures permises.")                

        return errors

    def detect_validity_errors(self, beginValidity, endValidity, bulletin_date= None):

        errors = []
        YY1, GG1 = beginValidity[0:2],  beginValidity[2:4] 
        YY2 , GG2 = endValidity[0:2], endValidity[2:4]

        MM1, YYYY1, MM2, YYYY2 = get_validityMMYYYY(YY1, YY2, bulletin_date)
        begin_num_days = monthrange(YYYY1, MM1)[1]
        end_num_days = monthrange(YYYY2, MM2)[1]

        if int(YY1) >= 1 and int(YY1) <= begin_num_days and int(GG1) >= 0 and int(GG1) <= 23 and int(YY2) >= 1 and int(YY2) <= end_num_days and int(GG2) >= 1 and int(GG2) <= 24:
            errors = self.check_validity(YYYY1, MM1, YY1, GG1, YYYY2, MM2, YY2 , GG2, self.TAF_type,bulletin_date)
        
        else:

            if int(YY1) == 0 or int(YY1) > begin_num_days:
               errors.append("begin validity: YY1 n'est pas valide, il doit etre compris entre 01 et 31")

            if int(GG1) > 23:
               errors.append("begin validity: GG1 n'est pas valide, il doit etre compris entre 00 et 23")

            if int(YY2) == 0 or int(YY2) > end_num_days:
               errors.append("end validity: YY2 n'est pas valide, il doit etre compris entre 01 et 31")

            if int(GG2) > 24:
               errors.append("end validity: GG2 n'est pas valide, il doit etre compris entre 01 et 24") 
        
        return errors                       

    def detect_wind_errors(self, wind):

        errors = []
        ddd = wind['windDirection']
        ff = wind['windSpeed']
        gust = wind['gustSpeed']
        unit = wind['windSpeedUnit']
                    
        if (ddd == 'VRB' and int(ff) > 3 and unit == 'KT') or (ddd == 'VRB' and float(ff) < 1.5 and unit == 'MPS'):
           errors.append("VRB n'est utilise que lorsque wind_speed ff < 3 KT ou ff < 1.5 MPS")
            
        elif ddd != 'VRB':
            if int(ddd) > 360:
                errors.append("la valeur de la direction du vent doit etre inferieure a 360 deg")
        
        '''
        elif (ddd == 'VRB' and ((int(ff) < 3 and unit == 'KT') or (float(ff) < 1.5 and unit == 'MPS'))) or (int(ddd) <= 360): # 3KT OR 1,5 ms–1 : all is right => check gust
            
            # gust field exists if: ff > 5ms–1 (10 nœuds) ==> fmfm >= ff + 10KT
            if (int(ff) > 10 and unit == 'KT') or (float(ff) > 5 and unit == 'MPS'):    
                if gust == None:
                   errors.append("la valeur de la vitesse des rafales n'existe pas")
                elif int(gust) < int(ff) + 10:
                   errors.append("la valeur de la vitesse des rafales doit respecter la regle: fmfm >= ff + 10KT")        
        '''            
        # gust field exists if: ff > 5ms–1 (10 nœuds) ==> fmfm >= ff + 10KT
        if (int(ff) > 10 and unit == 'KT') or (float(ff) > 5 and unit == 'MPS'):    
            if gust and int(gust) < int(ff) + 10:
                errors.append("la valeur de la vitesse des rafales doit respecter la regle: fmfm >= ff + 10KT")

        return errors

    def detect_visibility_errors(self, visibility):
        errors  = []

        if visibility < 800: 
            if visibility % 50 != 0:
               errors.append("la visibilite doit etre arrondie par défaut au multiple de 50 mètres le plus proche")

        elif visibility < 5000:
            if visibility % 100 != 0:
               errors.append("la visibilite doit etre arrondie par défaut au multiple de 100 mètres le plus proche")   

        elif visibility < 9999:
            if visibility % 1000 != 0:
               errors.append("la visibilite doit etre arrondie par défaut au multiple de 1000 mètres le plus proche")                  
                
        return errors

    def detect_weather_errors(self, visibility, weather):
        
        errors = []
        
        if weather != 'NSW':    
            for weather_element in weather:
                if weather_element not in self.WW_names['notation'].values:
                    errors.append("le phenomene " + weather_element +": est inconnu") #UP : observation exécutée par un système automatique??????
                else:
                    group_prec = 0
                    group_curr = 0
                    if (visibility > 5000) and ('FU' in weather_element or 'HZ' in weather_element or 'DU' in weather_element or ('SA' in weather_element and weather_element != 'DRSA')):
                        errors.append("FU, HZ, DU et SA sont utilisées uniquement lorsque la visibilité est portée par le phénomène indiqué à 5 000 mètres ou moins")
            
                    if ((visibility > 5000) or (visibility < 1000)) and ('BR' in weather_element):
                        errors.append(" w´w´ est chiffré BR lorsque la visibilité transmise dans le groupe VVVV est d’au moins 1 000 mètres et, au plus, de 5 000 mètres")

                    if (visibility > 1000) and ('FG' in weather_element and ('MI' not in weather_element or 'BC' not in weather_element or 'PR' not in weather_element or 'VC' not in weather_element)):
                        errors.append("w´w´ est chiffré FG sans les qualificatifs MI, BC, PR ou VC lorsque la visibilité transmise dans le groupe VVVV est inférieure à 1 000 mètres")
                    
                    if re.match(self.precipitation, weather_element):
                        group_curr = 1

                    elif re.match(self.darkening, weather_element):
                        group_curr = 2

                    elif re.match(self.others, weather_element):
                        group_curr = 3
                    
                    if group_curr > group_prec:
                        group_prec = group_curr
                    else:
                        if (group_prec == 1 and 'SN' in weather_element): #case 
                            group_prec = 0

                        else:
                            errors.append("des groupes w´w´ distincts doivent respecter l’ordre: précipitations, obscurcissement, autres")
                            break

        return errors

    def detect_cloud_errors(self, nsc, verticalVisibility, cloud):

        errors =[]
        CB_TCU = False 
        if nsc == True:
            pass

        else:   
            if verticalVisibility != None:
                pass
                    
            else:
                i = 0
                cpt_cloud = 0
                while i < len(cloud) :
                    CB_TCU = False 
                    if cloud[i]['cloudType'] :
                        CB_TCU = True
                    else :
                        if cpt_cloud == 1 and (cloud[i]['amount'] == 'FEW'):
                            errors.append("la deuxieme couche doit etre indiquée par SCT, BKN ou OVC")

                        if cpt_cloud == 2 and (cloud[i]['amount'] == 'FEW' or cloud[i]['amount'] == 'SCT'):
                            errors.append("la troisieme couche doit etre indiquee par BKN ou OVC")
                
                    if not CB_TCU :
                        cpt_cloud += 1
                    i += 1
            
        return errors

    def detect_any_base_in_change(self, base, change):

        for base_element in base:
            for change_element in change:
                if base_element == change_element:
                    return True
        return False

    def detect_msg_errors(self, decoded_msg, bulletin_date = None):
        
        errors = []
        msg_match = decoded_msg['fields']
        positions = decoded_msg['fields_positions']
        # reportStatus couldn't be invalid

        # cccc 
        #if msg_match['cccc'] not in self.cccc_DA['icao'].values and self.origin == 'ALG':
        #   errors.append({'error': ["La valeur de CCCC est invalide"], 'position': positions['cccc']})

        if not msg_match['cccc'] :
           errors.append({'error': ["La valeur de CCCC est invalide"], 'position': positions['cccc']})

        # issue_time
        issue_time_errors = self.detect_issue_time_errors(msg_match['issue_time'], bulletin_date)
        if len(issue_time_errors) > 0:
            errors.append({'error': issue_time_errors, 'position': positions['issue_time']})

        # nil / validity
        if msg_match['nil'] == False:
            

            # validity
            validity_errors = self.detect_validity_errors(msg_match['beginValidity'], msg_match['endValidity'], bulletin_date)
            if len(validity_errors) > 0:
                errors.append({'error': validity_errors, 'position': positions['beginValidity']})

            # CNL / WIND
            if not msg_match['cnl']:

                #wind
                wind_errors = self.detect_wind_errors(msg_match['wind'])
                if len(wind_errors) > 0:
                    errors.append({'error': wind_errors, 'position': positions['wind']})

                # CAVOK / visibility
                if msg_match['cavok'] == 'false':
                    
                    # visibility : 
                    visibility_errors = self.detect_visibility_errors(int(msg_match['visibility']))
                    if len(visibility_errors) > 0:
                        errors.append({'error': visibility_errors, 'position': positions['visibility']})
                    
                    # weather
                    if 'weather' in msg_match:
                        weather_errors = self.detect_weather_errors(int(msg_match['visibility']), msg_match['weather'])
                        if len(weather_errors) > 0:
                            errors.append({'error': weather_errors, 'position': positions['weather']}) 

                    # cloud
                    cloud_errors = self.detect_cloud_errors(msg_match['nsc'], msg_match['verticalVisibility'] ,msg_match['cloud'])
                    if len(cloud_errors) > 0:
                        errors.append({'error': cloud_errors, 'position': positions['cloud']})
                
                # temperatures



                # change groups
                if 'change' in msg_match:
                    
                    change_match = msg_match['change']
                    change_positions = positions['change']

                    i = 0
                    while i < len(change_match) :
                        
                        if change_match[i]['changeIndicator'] == 'FM':
                            
                            #issue_time
                            issue_time_errors = self.detect_issue_time_errors(change_match[i]['issue_time'], bulletin_date)
                            if len(issue_time_errors) > 0:
                                errors.append({'error': issue_time_errors, 'position': change_positions[i]['issue_time']})
                        '''
                        else: #PROB, TEMPO, BECMG   

                            # validity
                            validity_errors = self.detect_validity_errors(change_match[i]['beginValidity'], change_match[i]['endValidity'], bulletin_date)
                            if len(validity_errors) > 0:
                                errors.append({'error': validity_errors, 'position': change_positions[i]['beginValidity']})
                        '''    
                            # compare the validity of change group and the validity of base


                        # other fields

                        #wind
                        if 'wind' in change_match[i]:

                            if change_match[i]['wind'] == msg_match['wind']:
                               errors.append({'error': ["le groupe d'evolution "+ str( i+1 )+" ne doit pas contenir les phenomenes signales dans la partie base: cas du vent"] , 'position': change_positions[i]['wind']})
                            else:
                                wind_errors = self.detect_wind_errors(change_match[i]['wind'])
                                if len(wind_errors) > 0:
                                    errors.append({'error': wind_errors, 'position': change_positions[i]['wind']})

                        # visibility :
                        if 'visibility' in msg_match and 'visibility' in change_match[i] and change_match[i]['visibility']: 
                            if change_match[i]['visibility'] == msg_match['visibility']:
                               errors.append({'error': ["le groupe d'evolution "+ str( i+1 )+" ne doit pas contenir les phenomenes signales dans la partie base: cas de visibilite"], 'position': change_positions[i]['visibility']})
                            else:                            
                                visibility_errors = self.detect_visibility_errors(int(change_match[i]['visibility']))
                                if len(visibility_errors) > 0:
                                    errors.append( {'error': visibility_errors, 'position': change_positions[i]['visibility']})
                        
                        # weather
                        if 'weather' in msg_match and 'weather' in change_match[i]:

                            if self.detect_any_base_in_change(msg_match['weather'], change_match[i]['weather']): # if any weather element from msg_match exists in change_match
                               errors.append({'error': ["le groupe d'evolution "+ str( i+1 )+" ne doit pas contenir les phenomenes signale dans la partie base: cas du temps significatif"], 'position': change_positions[i]['weather']})
                            else:      
                                if 'visibility' in change_match[i] and change_match[i]['visibility']:                  
                                    weather_errors = self.detect_weather_errors(int(change_match[i]['visibility']), change_match[i]['weather'])
                                    if len(weather_errors) > 0:    
                                        errors.append({'error': weather_errors, 'position': change_positions[i]['weather']})


                        # cloud
                        if 'nsc' in change_match[i] and 'nsc' in msg_match:

                            if (change_match[i]['nsc'] == msg_match['nsc']) and (change_match[i]['verticalVisibility'] == msg_match['verticalVisibility']) and self.detect_any_base_in_change(msg_match['cloud'], change_match[i]['cloud']):
                                errors.append({'error': ["le groupe d'evolution "+ str( i+1 )+" ne doit pas contenir les phenomenes signale dans la partie base: cas des nuages"], 'position': change_positions[i]['nsc']})
                            else:
                                cloud_errors = self.detect_cloud_errors(change_match[i]['nsc'], change_match[i]['verticalVisibility'] ,change_match[i]['cloud'])
                                if len(cloud_errors) > 0:
                                    errors.append({'error': cloud_errors, 'position': change_positions[i]['nsc']})

                        i += 1

        return {'TAF_content': decoded_msg['TAF_content'], 'errors': errors}

    def detect_all_errors(self, messages, bulletin_date = None):

        decoder = TAF_decoder()
        all_errors = []
        for message in messages:
    
            message_valid = decoder.is_valid(message)
            if message_valid: # message match ==> check possible fields

                decoded_msg = decoder.decode_TAF_msg(message)
                all_errors.append(self.detect_msg_errors(decoded_msg, bulletin_date))
            
            else: # message doesnt match ==> no error detection
                all_errors.append({'TAF_content': message, 'errors': [{'error':['Erreur syntaxique'], 'position': -1}]})
        
        return all_errors