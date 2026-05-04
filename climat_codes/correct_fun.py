import re

checkings = [
    {'regex': '(CLIMAT)','nom': 'CLIMAT', 'facultative': False, 'error' : 'Mot clé CLIMAT manquant'},
    {'regex': '([0-9]{5})', 'nom': 'MMJJJ', 'insides': [
        {'regex': '([0-9]{2})', 'nom': 'MM', 'typeCheck': 'MinMax', 'Min': 1, 'Max':12, 'error' : 'hors de la plage' },
        {'regex': '([0-9]{3})', 'nom': 'JJJ'}
    ], 'facultative': False, 'error' : 'Le groupe MMJJJ manquant ou incorrect'},
    {'regex': '([0-9]{5})', 'nom': 'IIiii' , 'insides': [
        {'regex': '([0-9]{5})', 'nom': 'IIiii', 'typeCheck': 'MinMax', 'Min': 1001, 'Max':98998, 'error' : 'hors de la plage'},
    ], 'facultative': False, 'error' : 'Le groupe IIiii manquant ou incorrect'},
    {'regex': '(NIL)','nom': 'NIL', 'facultative': True, 'error' : 'Mot clé NIL incorrect'},
    
    {'regex': '(111)','nom': '111', 'facultative': False, 'numOfGroups': 9, 'error' : 'Le groupe 111 de la section 1 manquant'},
    {'regex': '(1[0-9/]{4})','nom': '1P0P0P0P0', 'insides': [
        {'regex': '(1)', 'nom': '1'},
        {'regex': '([0-9/]{4})', 'nom': 'P0P0P0P0', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 1P0P0P0P0 dans la section 1 incorrect'}, 
    {'regex': '(2[0-9/]{4})','nom': '2PPPP', 'insides': [
        {'regex': '(2)', 'nom': '2'},
        {'regex': '([0-9/]{4})', 'nom': 'PPPP', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 2PPPP dans la section 1 incorrect'},
    {'regex': '(3[0-9/]{7})','nom': '3SnTTTStStSt', 'insides': [
        {'regex': '(3)', 'nom': '3'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TTT', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'StStSt', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 3SnTTTStStSt dans la section 1 incorrect'},
    {'regex': '(4[0-9/]{8})','nom': '4SnTxTxTxSnTnTnTn', 'insides': [
        {'regex': '(4)', 'nom': '4'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TxTxTx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TnTnTn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 4SnTxTxTxSnTnTnTn dans la section 1 incorrect'},
    {'regex': '(5[0-9/]{3})','nom': '5eee', 'insides': [
        {'regex': '(5)', 'nom': '5'},
        {'regex': '([0-9/]{3})', 'nom': 'eee', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 5eee dans la section 1 incorrect'},
    {'regex': '(6[0-9/]{7})','nom': '6R1R1R1R1Rdnrnr', 'insides': [
        {'regex': '(6)', 'nom': '6'},
        {'regex': '([0-9/]{4})', 'nom': 'R1R1R1R1', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':8999, 'Min2': 9999, 'Max2':9999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{1})', 'nom': 'Rd', 'typeCheck': 'MinMax', 'Min': 0, 'Max':6, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'nrnr', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 6R1R1R1R1Rdnrnr dans la section 1 incorrect'},
    {'regex': '(7[0-9/]{6})','nom': '7S1S1S1PsPsPs', 'insides': [
        {'regex': '(7)', 'nom': '7'},
        {'regex': '([0-9/]{3})', 'nom': 'S1S1S1', 'typeCheck': 'MinMax', 'Min': 0, 'Max':744, 'error' : 'hors de la plage'},
        #{'regex': '([0-9/]{3})', 'nom': 'PsPsPs', 'typeCheck': 'MinMax', 'Min': 0, 'Max':100, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 7S1S1S1PsPsPs dans la section 1 incorrect'},
    {'regex': '(8[0-9/]{6})','nom': '8MpMpMtMtMtxMtn', 'insides': [
        {'regex': '(8)', 'nom': '8'},
        {'regex': '([0-9/]{2})', 'nom': 'MpMp', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'MtMt', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{1})', 'nom': 'Mtx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{1})', 'nom': 'Mtn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9, 'error' : 'hors de la plage'},
    ], 'facultative': False, 'error' : 'Le groupe 8MpMpMtMtMtxMtn dans la section 1 manquant ou incorrect'},
    {'regex': '(9[0-9/]{6})','nom': '9MeMeMrMrMsMs', 'insides': [
        {'regex': '(9)', 'nom': '9'},
        {'regex': '([0-9/]{2})', 'nom': 'MeMe', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'MrMr', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'MsMs', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
    ], 'facultative': False, 'error' : 'Le groupe 9MeMeMrMrMsMs dans la section 1 incorrect'},
    
    {'regex': '(222)','nom': '222', 'facultative': True, 'numOfGroups': 10, 'error' : 'Le groupe 222 de la section 2 incorrect'},
    {'regex': '(0[0-9/]{4})','nom': '0YbYc', 'insides': [
        {'regex': '(0)', 'nom': '0'},
        {'regex': '([0-9/]{2})', 'nom': 'YbYb', 'typeCheck': 'MinMax', 'Min': 0, 'Max':99, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YcYc', 'typeCheck': 'MinMax', 'Min': 0, 'Max':99, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 0YbYc dans la section 2 incorrect'},
    {'regex': '(1[0-9/]{4})','nom': '1P0P0P0P0', 'insides': [
        {'regex': '(1)', 'nom': '1'},
        {'regex': '([0-9/]{4})', 'nom': 'P0P0P0P0', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 1P0P0P0P0 dans la section 2 incorrect'},
    {'regex': '(2[0-9/]{4})','nom': '2PPPP', 'insides': [
        {'regex': '(2)', 'nom': '2'},
        {'regex': '([0-9/]{4})', 'nom': 'PPPP', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 2PPPP dans la section 2 incorrect'},
    {'regex': '(3[0-9/]{7})','nom': '3SnTTTStStSt', 'insides': [
        {'regex': '(3)', 'nom': '3'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TTT', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'StStSt', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 3SnTTTStStSt dans la section 2 incorrect'},
    {'regex': '(4[0-9/]{8})','nom': '4SnTxTxTxSnTnTnTn', 'insides': [
        {'regex': '(4)', 'nom': '4'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TxTxTx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TnTnTn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 4SnTxTxTxSnTnTnTn dans la section 2 incorrect'},
    {'regex': '(5[0-9/]{3})','nom': '5eee', 'insides': [
        {'regex': '(5)', 'nom': '5'},
        {'regex': '([0-9/]{3})', 'nom': 'eee', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 5eee dans la section 2 incorrect'},
     {'regex': '(6[0-9/]{7})','nom': '6R1R1R1R1nrnr', 'insides': [
        {'regex': '(6)', 'nom': '6'},
        {'regex': '([0-9/]{4})', 'nom': 'R1R1R1R1', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'nrnr', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 6R1R1R1R1nrnr dans la section 2 incorrect'},
    {'regex': '(7[0-9/]{3})','nom': '7S1S1S1', 'insides': [
        {'regex': '(7)', 'nom': '7'},
        {'regex': '([0-9/]{3})', 'nom': 'S1S1S1', 'typeCheck': 'MinMax', 'Min': 0, 'Max':744, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 7S1S1S1 dans la section 2 incorrect'},
    {'regex': '(8[0-9/]{6})','nom': '8YpYpYtYtYtxYtx', 'insides': [
        {'regex': '(8)', 'nom': '8'},
        {'regex': '([0-9/]{2})', 'nom': 'YpYp', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YtYt', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YtxYtx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'}
        ], 'facultative': False, 'error' : 'Le groupe 8YpYpYtYtYtxYtx dans la section 2 incorrect'},
    {'regex': '(9[0-9/]{6})','nom': '9YeYeYrYrYsYs', 'insides': [
        {'regex': '(9)', 'nom': '9'},
        {'regex': '([0-9/]{2})', 'nom': 'YeYe', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YrYr', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YsYs', 'typeCheck': 'MinMax', 'Min': 0, 'Max':30, 'error' : 'hors de la plage'}
        ], 'facultative': False, 'error' : 'Le groupe 9YeYeYrYrYsYs dans la section 2 incorrect'},
    
    {'regex': '(333)','nom': '333', 'facultative': True, 'numOfGroups': 9, 'error' : 'Le groupe 333 de la section 3 incorrect'}, 
    {'regex': '(0[0-9/]{4})','nom': '0T25T25T30T30', 'insides': [
        {'regex': '(0)', 'nom': '0'},
        {'regex': '([0-9/]{2})', 'nom': 'T25T25', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'T30T30', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 0T25T25T30T30 dans la section 3 incorrect'},
    {'regex': '(1[0-9/]{4})','nom': '1T35T35T40T40', 'insides': [
        {'regex': '(1)', 'nom': '1'},
        {'regex': '([0-9/]{2})', 'nom': 'T35T35', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'T40T40', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 1T35T35T40T40 dans la section 3 incorrect'},
    {'regex': '(2[0-9/]{4})','nom': '2Tn0Tn0Tx0Tx0', 'insides': [
        {'regex': '(2)', 'nom': '2'},
        {'regex': '([0-9/]{2})', 'nom': 'Tn0Tn0', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'Tx0Tx0', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 2Tn0Tn0Tx0Tx0 dans la section 3 incorrect'},
    {'regex': '(3[0-9/]{4})','nom': '3R01R01R05R05', 'insides': [
        {'regex': '(3)', 'nom': '3'},
        {'regex': '([0-9/]{2})', 'nom': 'R01R01', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'R05R05', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 3R01R01R05R05 dans la section 3 incorrect'},
    {'regex': '(4[0-9/]{4})','nom': '4R10R10R50R50', 'insides': [
        {'regex': '(4)', 'nom': '4'},
        {'regex': '([0-9/]{2})', 'nom': 'R10R10', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'R50R50', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 4R10R10R50R50 dans la section 3 incorrect'},
    {'regex': '(5[0-9/]{4})','nom': '5R100R100R150R150', 'insides': [
        {'regex': '(5)', 'nom': '5'},
        {'regex': '([0-9/]{2})', 'nom': 'R100R100', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'R150R150', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 5R100R100R150R150 dans la section 3 incorrect'},
    {'regex': '(6[0-9/]{4})','nom': '6S00S00S01S01', 'insides': [
        {'regex': '(6)', 'nom': '6'},
        {'regex': '([0-9/]{2})', 'nom': 'S00S00', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'S01S01', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 6S00S00S01S01 dans la section 3 incorrect'},
    {'regex': '(7[0-9/]{4})','nom': '7S10S10S50S50', 'insides': [
        {'regex': '(7)', 'nom': '7'},
        {'regex': '([0-9/]{2})', 'nom': 'S10S10', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'S50S50', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 7S10S10S50S50 dans la section 3 incorrect'},
    {'regex': '(8[0-9/]{6})','nom': '8F10F10F20F20F30F30', 'insides': [
        {'regex': '(8)', 'nom': '8'},
        {'regex': '([0-9/]{2})', 'nom': 'F10F10', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'F20F20', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'F30F30', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 8F10F10F20F20F30F30 dans la section 3 incorrect'},
    {'regex': '(9[0-9/]{6})','nom': '9V1V1V2V2V3V3', 'insides': [
        {'regex': '(9)', 'nom': '9'},
        {'regex': '([0-9/]{2})', 'nom': 'V1V1', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'V2V2', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'V3V3', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 9V1V1V2V2V3V3 dans la section 3 incorrect'},
    
    {'regex': '(444)','nom': '444', 'facultative': True, 'numOfGroups': 9, 'error' : 'Le groupe 444 de la section 4 incorrect'},
    {'regex': '(0[0-9/]{6})','nom': '0SnTxdTxdTxdYxYx', 'insides': [
        {'regex': '(0)', 'nom': '0'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TxdTxdTxd'},
        {'regex': '([0-9/]{2})', 'nom': 'YxYx'},
    ], 'facultative': True, 'error' : 'Le groupe 0SnTxdTxdTxdYxYx dans la section 4 incorrect'},
    {'regex': '(1[0-9/]{6})','nom': '1SnTndTndTndYnYn,', 'insides': [
        {'regex': '(1)', 'nom': '1'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TndTndTnd', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YnYn', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':31, 'Min2': 51, 'Max2':80, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 1SnTndTndTndYnYn dans la section 4 incorrect'},
    {'regex': '(2[0-9/]{6})','nom': '2SnTaxTaxTaxYaxYax', 'insides': [
        {'regex': '(2)', 'nom': '2'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TaxTaxTax'},
        {'regex': '([0-9/]{2})', 'nom': 'YaxYax', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':31, 'Min2': 51, 'Max2':80, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 2SnTaxTaxTaxYaxYax dans la section 4 incorrect'},
    {'regex': '(3[0-9/]{6})','nom': '3SnTanTanTanYanYan', 'insides': [
        {'regex': '(3)', 'nom': '3'},
        {'regex': '([0-9]{1})', 'nom': 'Sn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':1, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'TanTanTan'},
        {'regex': '([0-9/]{2})', 'nom': 'YanYan', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':31, 'Min2': 51, 'Max2':80, 'error' : 'hors de la plage'},
    ], 'facultative': True, 'error' : 'Le groupe 3SnTanTanTanYanYan dans la section 4 incorrect'},
    {'regex': '(4[0-9/]{6})','nom': '4RxRxRxRxYrYr', 'insides': [
        {'regex': '(4)', 'nom': '4'},
        {'regex': '([0-9/]{4})', 'nom': 'RxRxRxRx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':9999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YrYr', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':31, 'Min2': 51, 'Max2':80, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 4RxRxRxRxYrYr dans la section 4 incorrect'},
    {'regex': '(5[0-9/]{6})','nom': '5IwFxFxFxYfxYfx', 'insides': [
        {'regex': '(5)', 'nom': '5'},
        {'regex': '([0-9/]{1})', 'nom': 'Iw', 'typeCheck': 'MinMax2', 'Min1': 0, 'Max1':1, 'Min2': 3, 'Max2':4, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{3})', 'nom': 'FxFxFx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':999, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'YfxYfx', 'typeCheck': 'MinMax2', 'Min1': 1, 'Max1':31, 'Min2': 51, 'Max2':80, 'error' : 'hors de la plage'}
        ], 'facultative': True, 'error' : 'Le groupe 5IwFxFxFxYfxYfx dans la section 4 incorrect'},
    {'regex': '(6[0-9/]{4})','nom': '6DtsDtsDgrDgr', 'insides': [
        {'regex': '(6)', 'nom': '6'},
        {'regex': '([0-9/]{2})', 'nom': 'DtsDts', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'DgrDgr', 'typeCheck': 'MinMax', 'Min': 0, 'Max':31, 'error' : 'hors de la plage'},
        ], 'facultative': True, 'error' : 'Le groupe 6DtsDtsDgrDgr dans la section 4 incorrect'},
    {'regex': '(7[0-9/]{5})','nom': '7IyGxGxGnGn', 'insides': [
        {'regex': '(7)', 'nom': '7'},
        {'regex': '([0-9/]{1})', 'nom': 'Iy', 'typeCheck': 'MinMax', 'Min': 1, 'Max':3, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'GxGx', 'typeCheck': 'MinMax', 'Min': 0, 'Max':23, 'error' : 'hors de la plage'},
        {'regex': '([0-9/]{2})', 'nom': 'GnGn', 'typeCheck': 'MinMax', 'Min': 0, 'Max':23, 'error' : 'hors de la plage'},
        ], 'facultative': True, 'error' : 'Le groupe 7IyGxGxGnGn dans la section 4 incorrect'},
    {'regex': '(=)','nom' : '=', 'facultative': False, 'error' : 'Caractère de fin de message "=" manquant'},
    ]

def decoder(message, checkings) :
    if ' 555 ' in message :
        msg = message.split(" 555 ")[0] + "="
    else :
        msg = message
    valid = True
    indGrpNum = 0
    ind = 0
    err = []
    pos = 0
    msg_decoded = {}
    last_group_checked = ""
    last_section_checked = ""
    section = "section0"
    for check in checkings:
        # print(check['nom'])
        # print(msg)
        ind = ind + 1
        if indGrpNum != 0:
            indGrpNum = indGrpNum - 1
            msg_decoded[section][check['nom']] = None
            continue
        if check['nom'] in ['CLIMAT', '111', '222', '333', '444'] :
            if check['nom'] == 'CLIMAT' :
                section = "section0"
            else :
                section = "section" + check['nom'][0]
            msg_decoded[section] = {}
            if check['facultative'] :
                facultative_section = True
            else :
                facultative_section = False
        matchs = re.match(check['regex'] , msg)
        if matchs:
            last_group_checked = check['nom']
            last_section_checked = section
            toCheck = matchs.group(1)
            msg_decoded[section][check['nom']] = toCheck
            if check['nom'] == 'NIL' :
                pos += len(toCheck)
                msg = msg.replace(toCheck, '', 1)
                while checkings[ind]['nom'] != '=':
                    if checkings[ind]['nom'] in ['CLIMAT', '111', '222', '333', '444'] :
                        section = "section" + checkings[ind]['nom'][0]
                        msg_decoded[section] = {}
                    msg_decoded[section][checkings[ind]['nom']] = None
                    ind = ind + 1

                if re.match(checkings[-1]['regex'], msg) :
                    pos += 1
                    return valid, msg_decoded, err, pos
                else :
                    valid = False
                    err.append('Message NIL incorrect')
                    return valid, msg_decoded, err, pos
            if 'insides' in check:
                for inside in check['insides']:
                    insideMatch = re.match(inside['regex'] , toCheck)
                    if 'typeCheck' in inside:
                        if inside['typeCheck'] == 'MinMax':
                            if not('/' in insideMatch.group(1)) and not(inside['Min'] <= int(insideMatch.group(1)) and inside['Max'] >= int(insideMatch.group(1))):
                                valid = False
                                err.append('Erreur au niveau de '+ inside['nom'] + ' dans le groupe ' + check['nom'] + '. ' + inside['nom'] + ' ' + inside['error'] + ' [ ' + str(inside['Min']) + ' , ' + str(inside['Max']) + ' ]' )
                                return valid, msg_decoded, err, pos
                        if inside['typeCheck'] == 'MinMax2':
                            if not('/' in insideMatch.group(1)) and not(inside['Min1'] <= int(insideMatch.group(1)) and inside['Max1'] >= int(insideMatch.group(1))) and not(inside['Min2'] <= int(insideMatch.group(1)) and inside['Max2'] >= int(insideMatch.group(1))):
                                valid = False
                                err.append('Erreur au niveau de '+ inside['nom'] + ' dans le groupe ' + check['nom'] + '. ' + inside['nom'] + ' ' + inside['error'] + ' [ ' + str(inside['Min1']) + ' , ' + str(inside['Max1']) + ' ]' + ' ou [ ' + str(inside['Min2']) + ' , ' + str(inside['Max2']) + ' ]')
                                return valid, msg_decoded, err, pos
                    toCheck = toCheck.replace(insideMatch.group(1), '', 1)
            msg = msg.replace(matchs.group(1), '', 1)
            pos += len(matchs.group(1))
            match_space = re.match('( )' , msg)
            if match_space:
                pos += 1
                msg = msg.replace(match_space.group(1), '', 1)
            else:
                while checkings[ind]['nom'] != '=':
                    if checkings[ind]['nom'] in ['CLIMAT', '111', '222', '333', '444'] :
                        if checkings[ind]['nom'] == 'CLIMAT' :
                            section = "section0"
                        else :
                            section = "section" + checkings[ind]['nom'][0]
                        msg_decoded[section] = {}
                        if checkings[ind]['facultative'] :
                            facultative_section = True
                        else :
                            facultative_section = False
                    msg_decoded[section][checkings[ind]['nom']] = None
                    if checkings[ind]['facultative']:
                        ind = ind + 1
                    else:
                        if facultative_section :
                            ind = ind + 1
                        else :
                            valid = False
                            err.append('Espace manquant après ' + matchs.group(0) )
                            return valid, msg_decoded, err, pos
                return valid, msg_decoded, err, pos
        else:
            msg_decoded[section][check['nom']] = None
            if 'facultative' in check and check['facultative']:
                if 'numOfGroups' in check:
                    indGrpNum = check['numOfGroups']
                continue
            valid = False
            err.append('Message incorrect. ' +  'Groupe(s) non reconnu(s) après le groupe '+ last_group_checked + ' au niveau de la ' + last_section_checked)
            return valid, msg_decoded, err, pos
    valid = False
    if last_group_checked != "" :
        err.append('Message incorrect. ' +  'Groupe(s) non reconnu(s) après le groupe '+ last_group_checked + ' au niveau de la ' + last_section_checked)
    else :
        err.append('Message incorrect. ' +  'Un groupe non reconnu rencontré ')
    return valid, msg_decoded, err, pos


def divide_into_messages (content) :
    all_msgs = ' '.join(content.split())
    list_msgs = []
    msgs_regex_match = re.finditer("CLIMAT[^=]*=", all_msgs)
    for msg in msgs_regex_match :
        list_msgs.append(msg.group(0))
    return list_msgs


def messages_decoder_corrector_climat (msg_content) :
    #   Lancer la correction et le décodage d’un bulletin Climat 
    list_msgs = divide_into_messages(msg_content)
    list_err = []
    list_decoded = []
    if not list_msgs :
        content = ' '.join(msg_content.split())
        bulletin_nil = re.search("(CS)([A-Z]{2})([0-9]{2}) ([A-Z]{4}) ([0-9]{6})( [A-Z]{3})? NIL", content)
        if not bulletin_nil :
            err = {}
            err["message"] = msg_content
            err["message_erreurs"] = ["Message non reconnu. Message Attendu commençant par 'CLIMAT' et se terminant par '=' Ou un bulletin NIL."]
            err["position"] = 0
            list_err.append(err)
    for msg in list_msgs :
        err = {}
        err["message"] = msg
        valid, decoded_msg, erreurs, pos = decoder(msg, checkings)
        if valid :
            err["decoded_message"] = decoded_msg
            list_decoded.append(err)
            err["message_erreurs"] = []
            err["position"] = -1
            list_err.append(err)
        else :
            err["message_erreurs"] = erreurs
            err["position"] = pos
            list_err.append(err)
    return list_decoded, list_err



def from_climat_bulletin_to_array(entete, content_bulletin) :
    # Ajoute le groupe « CLIMAT », transmis à part, à tous les messages
    arr_content = ""
    content_bulletin += "\r\r\n"
    entete_match = re.search("(" +entete + ")(\r\r\n)" , content_bulletin)
    arr_content += entete_match.group(1)
    type_match = re.search("CLIMAT", content_bulletin)
    if type_match :
        common_factor = re.search("CLIMAT [0-9]{5}", content_bulletin)

        if common_factor :
            common_factor = common_factor.group(0)
        else :
            common_factor = "CLIMAT"
        msg_match = re.finditer("(\r\r\n)+([0-9]{5}([^=])+=)", content_bulletin)
        for msg in msg_match :
            arr_content += "\r\r\n" + common_factor + "\r\r\n" + msg.group(2)
        
        return arr_content + "\r\r\n"
    else :
        return arr_content + "\r\r\n" + "NIL"



def formate_climat_bulletin_update_position(originalcontent, entete, arr_msg ) :
    # Met à jour la position des erreurs
    content = originalcontent
    msgs_len = 0
    entete_match = re.search(".*(" + entete + ")", content,flags=re.DOTALL)

    if entete_match :
        msgs_len += len(entete_match.group(0))
        
    first = True 
    
    msg_prec = entete_match.group(0)
    content = content.replace(msg_prec, "")
    for msg in arr_msg :
        regex_msg = "|".join(msg["message"].replace("=", "").split())
        if first :
            msg_match = re.search("(CLIMAT)(" + regex_msg + "|\n|\r|\s)+=", content)
        else :
            msg_match = re.search("[0-9]{5}(" + regex_msg + "|\n|\r|\s)+=", content)
        
 
        if msg_match :
            msg_act = msg_match.group(0)
        else :
            msg_act = msg["message"]

        
        spaces_between_messages = re.search(msg_prec + "((\n|\r|\s)+)" + msg_act, originalcontent)
        if spaces_between_messages :
            msgs_len += len(spaces_between_messages.group(1))
        
        
        if msg["message_erreurs"] :
            if msg["position"] ==-1 :
                msg["position"] = msgs_len 
            else :
                list_regex = msg["message"][:msg["position"]].split()
                list_regex.sort(key=len, reverse = True)
                regex_msg_pos = "|".join(list_regex)
                if msg["position"] > 0 : 
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+"+msg["message"][:msg["position"]-1].split()[-1],msg_act )
                else:
                    whitespace_count = re.search("(" + regex_msg_pos + "|\s|\r|\n)+",msg_act )

                if whitespace_count:
                    msg["position"] = msgs_len   + len(whitespace_count.group(0))
                else :
                    msg["position"] = msgs_len 
        else :
            msg["position"] = -1

        
        if first :
            first = False
        msgs_len += len(msg_act)
        msg_prec = msg_act
        content = content.replace(msg_prec, "")

    errors = []
    for msg_element in arr_msg :
        if msg_element["message_erreurs"] :
            errors.append(msg_element)
    return errors





def myChecker(msg, checkings):
    indGrpNum = 0
    ind = 0
    last_group_checked = ""
    for check in checkings:
        ind = ind + 1
        if indGrpNum != 0:
            indGrpNum = indGrpNum - 1
            continue
        matchs = re.match(check['regex'] , msg)
        if matchs:
            if check['regex'] == "(NIL)" :
                msg = msg.replace(matchs.group(1), '', 1)
                if re.match(checkings[-1]['regex'], msg) :
                    return("good NIL message")
                else :
                    return('bad NIL message')
            if 'insides' in check:
                toCheck = matchs.group(1)
                for inside in check['insides']:
                    insideMatch = re.match(inside['regex'] , toCheck)
                    if 'typeCheck' in inside:
                        if inside['typeCheck'] == 'MinMax':
                            if not('/' in insideMatch.group(1)) and not(inside['Min'] <= int(insideMatch.group(1)) and inside['Max'] >= int(insideMatch.group(1))):
                                return('error at '+ inside['nom'])
                        if inside['typeCheck'] == 'MinMax2':
                            if not('/' in insideMatch.group(1)) and not(inside['Min1'] <= int(insideMatch.group(1)) and inside['Max1'] >= int(insideMatch.group(1))) and not(inside['Min2'] <= int(insideMatch.group(1)) and inside['Max2'] >= int(insideMatch.group(1))):
                                return('error at '+ inside['nom'])
                    toCheck = toCheck.replace(insideMatch.group(1), '', 1)
            msg = msg.replace(matchs.group(1), '', 1)
            match_space = re.match('( )' , msg)
            if match_space:
                msg = msg.replace(match_space.group(1), '', 1)
            else:
                while checkings[ind]['regex'] != '(=)':
                    if checkings[ind]['facultative']:
                        ind = ind + 1
                    else:
                        return ('no space after ' + matchs.group(0))
                return("good message")
        else:
            if 'facultative' in check and check['facultative']:
                if 'numOfGroups' in check:
                    indGrpNum = check['numOfGroups']
                continue
            return('bad message.')


"""
msg = ""
msg = "CLIMAT  04022\n 60492 111 10028 20134 30155024 402150109 5129 60065/08 7//////       \n    8000000 9000000\n      333 00601 31005 40300 8130000\n      444 0023611 1011103 2033411 3006203 4015114 5117020 60100      \n     721806="
msg += "\r\r\n"
msg += "CLIMAT 04022 60395 NIL 258="
msg += "\r\r\n"
msg += "CLIMAT 04022 60403 111 19854 20122 30149022 402240087 5121 60025/03 7197051\n 8000000 9000000\n      333 00701 30501 40100 81300\n      444 0019012 1007903 2030912 3001403 4017620 5116051 60000\n 711806="
msg += "\r\r\n"
#msg += "CLIMAT 04022 60452 111 10120 20125 30165015 401960141 5144 60016/05 7//////\n 8////// 9000000\n 333 00200 30801 40000 8240300\n 444 0019919 025841 1013402 2025817 3010903 4005310 5123020 60100 711806="
msg += "\r\r\n"

#msg = ' '.join(msg.split())
a, b =  messages_decoder_corrector (msg)
print(a)
print("**************************************************************************************")

print(b )
#print(decoder(msg, checkings))
"""