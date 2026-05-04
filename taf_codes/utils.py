from datetime import datetime, timezone, timedelta, tzinfo

def get_MMYYYY( dd, bulletin_date = None): 
   
    '''to convert issuetime [ddhhmmZ] to [YYYY-MM-ddThh:mm:ssZ], assuming that the issue_time is max one mounth before today's date'''
    #today = datetime.now(timezone.utc)
    if bulletin_date :
        today = bulletin_date
    else :
        today = datetime.now(timezone.utc)
    
    if today.day == 1 and int(dd) > 1: # ==> issue_day is in the past month
        if today.month - 1 == 0: # ==> issue_month is in the past year
            MM = 12
            YYYY = today.year - 1
        else: 
            MM = today.month - 1
            YYYY = today.year
    else: # ==> issue_day is in the actual month, issue_month is in the actual year
        MM = today.month
        YYYY = today.year   
    return MM, YYYY



def get_validityMMYYYY(dd1, dd2, bulletin_date= None):
    
    MM1, YYYY1 = get_MMYYYY(dd1, bulletin_date)
    if int(dd2) >= int(dd1): #dd1, dd2 same month and same year
        MM2 = MM1
        YYYY2 = YYYY1 
    else: # dd2 after dd1
        if int(dd1) > int(dd2): # dd1, dd2 not same month 
            if MM1 + 1 > 12: # dd1, dd2 not same year
                MM2 = 1
                YYYY2 = YYYY1 + 1
            else: # dd1, dd2 same year
                MM2 = MM1 + 1
                YYYY2 = YYYY1
    return MM1, YYYY1, MM2, YYYY2

