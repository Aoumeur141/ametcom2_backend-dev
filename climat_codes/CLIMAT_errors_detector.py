import re
from datetime import datetime
from calendar import monthrange

class CLIMAT_errors_detector:
    def __init__(self, tac_array):
        self.tac_array = tac_array

    def get_days_number(self):
        # we can deduct year/month values from current year/month
        year = datetime.utcnow().year
        month = datetime.utcnow().month
        if month == 1:
            year -= 1
            month = 12
        else:
            month -= 1
        return int(monthrange(year, month)[1])

    def check_MMJJJ(self, MMJJJ):
        error = ''
        current_month = datetime.utcnow().month
        current_year = datetime.utcnow().year % 100
        MM = MMJJJ[0:2]
        JJJ = MMJJJ[2:5]
        # december case
        if current_month == 1:
            current_month = 13
            current_year -= 1
        
        if (int(MM) != current_month -1) and (int(JJJ) != current_year):
            error = "Le mois et l'année indiqué dans le groupe MMJJJ ne sont pas valides"
        elif (int(MM) != current_month -1):
            error = "Le mois indiqué dans le groupe MMJJJ n'est pas valide"
        elif (int(JJJ) != current_year):
            error = "L'année indiquée dans le groupe MMJJJ n'est pas valide"

        return error

    def detect_errors_section0(self, tac_message):
        errors = []
        if tac_message[0:6] != 'CLIMAT':
            errors.append({'message': 'Le message CLIMAT doit commencer par le mot CLIMAT', 'position': 0})        
        else:
            if tac_message[6] != ' ':
                errors.append({'message': 'Un espace est attendu apres le mot CLIMAT', 'position': 6})    
            else:
                if re.match(r'[0-9]{5}', tac_message[7:12]) == None:
                    errors.append({'message': "Le groupe MMJJJ n'est pas valide", 'position': 7})
                else:
                    MMJJJ_error = self.check_MMJJJ(tac_message[7:12]) 
                    if MMJJJ_error != '':
                        errors.append({'message': MMJJJ_error, 'position': 7})
                    if tac_message[12] != '\n':
                        errors.append({'message': 'Un saut de ligne est attendu apres le groupe MMJJJ', 'position': 12})
                    else:
                        if re.match(r'[0-9]{5}', tac_message[13:18]) == None:
                            errors.append({'message': "Le groupe IIiiii n'est pas valide", 'position': 13})
                        else:
                            if tac_message[18] != ' ':
                                errors.append({'message': "Un espace est attendu apres le groupe IIiiii", 'position': 18})
            return errors

    def detect_errors_section1_g9(self, tac_message, position):
        
        errors = []

        if not re.match(r'9[0-9]{6}', tac_message[position : position + 7]):
            errors.append({'message': "Le groupe 9_meme_mrmr_msms n'est pas valide", 'position': position}) # contains only numbers
        else:
            days_nbr = self.get_days_number()
            if int(tac_message[position + 1 : position + 3]) > days_nbr:
                errors.append({'message': "Le groupe 9_meme_mrmr_msms: Le nombre de jour manquant dans les releves de tension de vapeur n'est pas valide", 'position': position})
            
            if int(tac_message[position + 3 : position + 5]) > days_nbr:
                errors.append({'message': "Le groupe 9_meme_mrmr_msms: Le nombre de jour manquant dans les releves de precipitations n'est pas valide", 'position': position})
            
            if int(tac_message[position + 5 : position + 7]) > days_nbr:
                errors.append({'message': "Le groupe 9_meme_mrmr_msms: Le nombre de jour manquant dans les releves de duree d'insolation n'est pas valide", 'position': position})

            position += 7
            if tac_message[position] != '\n': #the end of section1, end caracter
                errors.append({'message': "Un saut de ligne est attendu apres le groupe 9_meme_mrmr_msms", 'position': position})
            else:
                position += 1

        return position, errors

    def detect_errors_section1_g8(self, tac_message, position):
        
        errors = []

        if not re.match(r'8[0-9]{6}', tac_message[position : position + 7]):
            errors.append({'message': "Le groupe 8_mpmp_mtmt_mtxmtx n'est pas valide", 'position': position}) # contains only numbers
        else:
            days_nbr = self.get_days_number()
            if int(tac_message[position + 1 : position + 3]) > days_nbr:
                errors.append({'message': "Le groupe 8_mpmp_mtmt_mtxmtx: Le nombre de jour manquant dans les releves de pression n'est pas valide", 'position': position})
            
            if int(tac_message[position + 3 : position + 5]) > days_nbr:
                errors.append({'message': "Le groupe 8_mpmp_mtmt_mtxmtx: Le nombre de jour manquant dans les releves de temperature de l'air n'est pas valide", 'position': position})
            
            if int(tac_message[position + 5 : position + 7]) > days_nbr:
                errors.append({'message': "Le groupe 8_mpmp_mtmt_mtxmtx: Le nombre de jour manquant dans les releves de temperature extreme n'est pas valide", 'position': position})

            position += 7
            if tac_message[position] != ' ': # todo ; check if it's just a whitespace or whitespace + /n
                errors.append({'message': "Un espace est attendu apres le groupe 8_mpmp_mtmt_mtxmtx", 'position': position})
            else:
                position += 1

        return position, errors

    def detect_errors_section1_g7(self, tac_message, position):
        
        errors = []
        if not re.match(r'7(([0-9]{3})|([\/]{3})){2}', tac_message[position: position+7]):
            errors.append({'message': "Le groupe 7S1S1S1_pspsps n'est pas valide", 'position': position})
        else:
            if tac_message[position + 1 : position + 4] != '///':
                max_insolation = self.get_days_number() * 24
                if int(tac_message[position + 1: position + 4]) > max_insolation: # max_insolation == 744 hours in case 31 days in the month; 
                    errors.append({'message': "La quantite d'insolation dans le groupe 7S1S1S1_pspsps doit etre compris entre 0 et "+ max_insolation, 'position': position})

            ''' peut depasse 100; on le verifie par rapport a la valeur de la normale
            if tac_message[position + 4: position + 7] != '///':
                if int(tac_message[position + 4: position + 7]) > 100:
                    errors.append({'message': "Le pourcentage d'insolation dans le groupe 7S1S1S1_pspsps doit etre compris entre 0 et 100", 'position': position})'''
            
            position += 7
            if tac_message[position] != ' ':
                errors.append({'message': "Un espace est attendu apres le groupe 7S1S1S1_pspsps", 'position': position})
            else:
                position += 1  
        return position, errors  

    def detect_errors_section1_g6(self, tac_message, position):

        errors = []
        if not re.match(r'6([0-9]{4}|[\/]{4})([0-9\/])([0-9]{2}|[\/]{2})', tac_message[position: position+8]):
            errors.append({'message': "Le groupe 6_R1R1R1R1_Rd_nrnr n'est pas valide", 'position': position})
            
        else:         
            if not re.match(r'[0-6\/]', tac_message[position + 5]) :
                errors.append({'message': "L'indicateur Rd dans le groupe 6_R1R1R1R1_Rd_nrnr n'est pas valide", 'position': position})

            if tac_message[position + 6: position + 8] != '//':
                if int(tac_message[position + 6: position + 8]) > self.get_days_number(): 
                    errors.append({'message': "Le nombre de jours nrnr dans le groupe 6_R1R1R1R1_Rd_nrnr n'est pas valide", 'position': position})   
            
            position += 8
            if tac_message[position] != ' ':
                errors.append({'message': "Un espace est attendu apres le groupe 6_R1R1R1R1_Rd_nrnr", 'position': position})
            else:
                position += 1

        return position, errors

    def detect_errors_section1_g1_g5(self, tac_message):
        # section 1 starts at position 19
        errors = []
        position = 19
        # NIL case
        if tac_message[position : position + 3] != 'NIL':

            if tac_message[position : position + 3] != '111':
                errors.append({'message': "L'identifiant de la section 1 n'est pas valide", 'position': position})
            else:
                position += 3
                if tac_message[position] != ' ':
                    errors.append({'message': "Un espace est attendu apres l'identifiant de la section 1", 'position': position})
                else:
                    position += 1
                    if not re.match(r'1([0-9]{4}|[\/]{4})', tac_message[position: position+5]):
                        errors.append({'message': "Le groupe 1P0P0P0P0 n'est pas valide", 'position': position})
                    else:
                        position += 5
                        if tac_message[position] != ' ':
                            errors.append({'message': "Un espace est attendu apres le groupe 1P0P0P0P0", 'position': position})
                        else:
                            position += 1
                            if not re.match(r'2([0-9]{4}|[\/]{4})', tac_message[position: position+5]):
                                errors.append({'message': "Le groupe 2PPPP n'est pas valide", 'position': position})
                            else:
                                position += 5
                                if tac_message[position] != ' ':
                                    errors.append({'message': "Un espace est attendu apres le groupe 2PPPP", 'position': position})
                                else:
                                    position += 1 
                                    if not re.match(r'3[01\/]([0-9]{3}|[\/]{3}){2}', tac_message[position: position+8]):
                                        errors.append({'message': "Le groupe 3snTTTststst n'est pas valide", 'position': position})
                                    else:
                                        position += 8
                                        if tac_message[position] != ' ':
                                            errors.append({'message': "Un espace est attendu apres le groupe 3snTTTststst", 'position': position}) 
                                        else:
                                            position += 1
                                            if not re.match(r'4([0-9]{4}|[\/]{4}){2}', tac_message[position: position+9]):
                                                errors.append({'message': "Le groupe 4_snTxTxTxTx_snTnTnTn n'est pas valide", 'position': position})
                                            else:
                                                position += 9
                                                if tac_message[position] != ' ':
                                                    errors.append({'message': "Un espace est attendu apres le groupe 4_snTxTxTxTx_snTnTnTn", 'position': position})
                                                else:
                                                    position += 1
                                                    if not re.match(r'5([0-9]{3}|[\/]{3})', tac_message[position: position+4]):
                                                        errors.append({'message': "Le groupe 5eee n'est pas valide", 'position': position})
                                                    else:
                                                        position += 4
                                                        if tac_message[position] != ' ':
                                                            errors.append({'message': "Un espace est attendu apres le groupe 5eee", 'position': position})
                                                        else:
                                                            position += 1
        else:
            return position + 3, None
        return position, errors  

    def detect_errors_section1(self, tac_message, position):
        pass
    def detect_errors_section2(self, tac_message, position):
        pass
    
    def detect_errors_section3(self, tac_message, position):
        
        errors = []
        if tac_message[position : position + 3] != '333':
            errors.append({'message': "L'identifiant de la section 3 n'est pas valide", 'position': position})
        else:
            position += 3
            if tac_message[position] != ' ':
                errors.append({'message': "Un espace est attendu apres l'identifiant de la section 3", 'position': position})
            else:
                position += 1

                present_group = tac_message[position]
                if present_group == 1:
                    pass

        return position, errors

    def detect_errors(self):

        errors_array = []
        for tac_message in self.tac_array:
            
            tac_errors = []
            if not re.match(r'([^=]+)=$', tac_message):
                tac_errors.append({'message': "Un seul caractère délimiteur = est attendu à la fin du message", 'position': len(tac_message)})
            else:
                section0_errors = self.detect_errors_section0(tac_message)
                if section0_errors != [] :
                    tac_errors.append(section0_errors)
                else:
                    current_position, section1_g1_g5_errors = self.detect_errors_section1_g1_g5(tac_message)
                    if section1_g1_g5_errors == None: # presence of NIL; check if NIL is followed by '='
                        if tac_message[current_position] != '=':
                            tac_errors.append({'message': "Un caractère délimiteur = est attendu apres le mot NIL", 'position': current_position})
                    elif section1_g1_g5_errors != []: 
                        tac_errors.append(section1_g1_g5_errors)
                    else:
                        current_position, section1_g6_errors = self.detect_errors_section1_g6(tac_message, current_position)
                        if section1_g6_errors != []:
                            tac_errors.append(section1_g6_errors)
                        else:
                            current_position, section1_g7_errors = self.detect_errors_section1_g7(tac_message, current_position)
                            if section1_g7_errors != []:
                                tac_errors.append(section1_g7_errors)
                            else:
                                current_position, section1_g8_errors = self.detect_errors_section1_g8(tac_message, current_position)
                                if section1_g8_errors != []:
                                    tac_errors.append(section1_g8_errors)
                                else:
                                    current_position, section1_g9_errors = self.detect_errors_section1_g9(tac_message, current_position)
                                    if section1_g9_errors != []:
                                        tac_errors.append(section1_g9_errors)
                                    else:

                                        # section 2 errors detection 
                                        self.detect_errors_section2(tac_message, current_position)

                                        # section 3 errors detection




            errors_array.append({'content': tac_message, 'errors': tac_errors})
        
        return errors_array