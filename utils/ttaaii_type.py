def get_type_ttaaii(ttaaii):
    ttaaii_liste = dict.fromkeys(['AC', 'AG', 'AH', 'AI', 'AO', 'AR', 'AS', 'AU', 'AW', 'AX',
                                  'CA', 'CE', 'CH', 'CO', 'CS', 'CX' ,'FA', 'FB', 'FC', 'FD',
                                  'FE', 'FF', 'FG', 'FH', 'FI', 'FJ', 'FK', 'FL', 'FM', 'FO', 
                                  'FP', 'FQ', 'FR', 'FS', 'FT', 'FU', 'FV', 'FW', 'FX', 'FZ', 
                                  'NA', 'NG', 'NH', 'NN', 'NO', 'NP', 'NT', 'NW', 'SA', 'SB', 
                                  'SC', 'SD', 'SE', 'SF', 'SG', 'SH', 'SI', 'SL', 'SM', 'SN',
                                  'SO', 'SP', 'SR', 'SS', 'ST', 'SU', 'SV', 'SW', 'SX', 'SY', 
                                  'SZ', 'TB', 'TC', 'TH', 'TR', 'TT', 'TW', 'TX', 'UA', 'UD', 
                                  'UE', 'UF', 'UG', 'UH', 'UI', 'UK', 'UL', 'UM', 'UN', 'UP', 
                                  'UQ', 'UR', 'US', 'UT', 'UX', 'UY', 'UZ', 'WA', 'WC', 'WE', 
                                  'WF', 'WG', 'WH', 'WO', 'WR', 'WS', 'WT', 'WU', 'WV', 'WW'], False)

    ttaaii_liste.update(dict.fromkeys(['DA', 'DB', 'DC', 'DD', 'DE', 'DG', 'DH', 'DJ', 'DK', 'DM',
                                       'DN', 'DO', 'DP', 'DQ', 'DR', 'DT', 'DU', 'DV', 'DW', 'DZ',
                                       'GA', 'GB', 'GC', 'GD', 'GE', 'GG', 'GH', 'GJ', 'GK', 'GM',
                                       'GN', 'GO', 'GP', 'GQ', 'GR', 'GT', 'GU', 'GV', 'GW', 'GZ',
                                       'HA', 'HB', 'HC', 'HD', 'HE', 'HG', 'HH', 'HJ', 'HK', 'HM',
                                       'HN', 'HO', 'HP', 'HQ', 'HR', 'HT', 'HU', 'HV', 'HW', 'HZ',
                                       'YA', 'YB', 'YC', 'YD', 'YE', 'YG', 'YH', 'YJ', 'YK', 'YM',
                                       'YN', 'YO', 'YP', 'YQ', 'YR', 'YT', 'YU', 'YV', 'YW', 'YZ',
                                       'IN', 'IO', 'IP', 'IS', 'IT', 'IU', 'IX', 'JN', 'JO', 'JP',
                                       'JS', 'JT', 'JU', 'JX', 'OD', 'OE', 'OF', 'OG', 'OH', 'OI',
                                       'OQ', 'OR', 'OS', 'OT', 'OU', 'OV', 'OW', 'OX', 'EC', 'EF', 
                                       'EI', 'ES', 'EV', 'EW', 'EY', 'EZ', 'PA', 'PB', 'PC', 'PD', 
                                       'PE', 'PF', 'PG', 'PH', 'PI', 'PJ', 'PK', 'PL', 'PM', 'PN',
                                       'PO', 'PP', 'PQ', 'PR', 'PS', 'PT', 'PU', 'PV', 'PW', 'PX',
                                       'PY', 'PZ', 'QA', 'QB', 'QC', 'QD', 'QE', 'QF', 'QG', 'QH',
                                       'QI', 'QJ', 'QK', 'QL', 'QM', 'QN', 'QO', 'QP', 'QQ', 'QR',
                                       'QS', 'QT', 'QU', 'QV', 'QW', 'QX', 'QY', 'QZ', 'LA', 'LC',
                                       'LK', 'LP', 'LS', 'LT', 'LU', 'LV', 'LW', 'LY',], True))
    return ttaaii_liste.get(ttaaii, True)

def get_ttaaii_type_fichier(ttaaii):
    ttaaii_liste = dict.fromkeys(['DA', 'DB', 'DC', 'DD', 'DE', 'DG', 'DH', 'DJ', 'DK', 'DM',
                                  'DN', 'DO', 'DP', 'DQ', 'DR', 'DT', 'DU', 'DV', 'DW', 'DZ',
                                  'GA', 'GB', 'GC', 'GD', 'GE', 'GG', 'GH', 'GJ', 'GK', 'GM',
                                  'GN', 'GO', 'GP', 'GQ', 'GR', 'GT', 'GU', 'GV', 'GW', 'GZ',
                                  'HA', 'HB', 'HC', 'HD', 'HE', 'HG', 'HH', 'HJ', 'HK', 'HM',
                                  'HN', 'HO', 'HP', 'HQ', 'HR', 'HT', 'HU', 'HV', 'HW', 'HZ',
                                  'OD', 'OE', 'OF', 'OG', 'OH', 'OI', 'OQ', 'OR', 'OS', 'OT',
                                  'OU', 'OV', 'OW', 'OX', 'YA', 'YB', 'YC', 'YD', 'YE', 'YG',
                                  'YH', 'YJ', 'YK', 'YM', 'YN', 'YO', 'YP', 'YQ', 'YR', 'YT',
                                  'YU', 'YV', 'YW', 'YZ',], "grib")

    ttaaii_liste.update(dict.fromkeys(['IN', 'IO', 'IP', 'IS', 'IT', 'IU', 'IX', 'JN', 'JO', 'JP',
                                       'JS', 'JT', 'JU', 'JX'], "bufr"))
    return ttaaii_liste.get(ttaaii, "autre")

def get_type_donnee(ttaaii):
    ttaaii_liste = dict.fromkeys([
        'AC', 'AG', 'AH', 'AI', 'AO', 'AR', 'AS', 'AU', 'AW', 'AX',
        'CA', 'CE', 'CH', 'CO', 'CS', 'CX', 'FA', 'FB', 'FC', 'FD', 
        'FE', 'FF', 'FG', 'FH', 'FI', 'FJ', 'FK', 'FL', 'FM', 'FO', 
        'FP', 'FQ', 'FR', 'FS', 'FT', 'FU', 'FV', 'FW', 'FX', 'FZ', 
        'NA', 'NG', 'NH', 'NN', 'NO', 'NP', 'NT', 'NW', 'SA', 'SB', 
        'SC', 'SD', 'SE', 'SF', 'SG', 'SH', 'SI', 'SL', 'SM', 'SN', 
        'SO', 'SP', 'SR', 'SS', 'ST', 'SU', 'SV', 'SW', 'SX', 'SY', 
        'SZ', 'TB', 'TC', 'TH', 'TR', 'TT', 'TW', 'TX', 'UA', 'UD', 
        'UE', 'UF', 'UG', 'UH', 'UI', 'UK', 'UL', 'UM', 'UN', 'UP', 
        'UQ', 'UR', 'US', 'UT', 'UX', 'UY', 'UZ', 'WA', 'WC', 'WE', 
        'WF', 'WG', 'WH', 'WO', 'WR', 'WS', 'WT', 'WU', 'WV', 'WW',
    ], "text")
    ttaaii_liste.update(dict.fromkeys([
        'DA', 'DB', 'DC', 'DD', 'DE', 'DG', 'DH', 'DJ', 'DK', 'DM',
        'DN', 'DO', 'DP', 'DQ', 'DR', 'DT', 'DU', 'DV', 'DW', 'DZ',
        'GA', 'GB', 'GC', 'GD', 'GE', 'GG', 'GH', 'GJ', 'GK', 'GM',
        'GN', 'GO', 'GP', 'GQ', 'GR', 'GT', 'GU', 'GV', 'GW', 'GZ',
        'HA', 'HB', 'HC', 'HD', 'HE', 'HG', 'HH', 'HJ', 'HK', 'HM',
        'HN', 'HO', 'HP', 'HQ', 'HR', 'HT', 'HU', 'HV', 'HW', 'HZ',
        'OD', 'OE', 'OF', 'OG', 'OH', 'OI', 'OQ', 'OR', 'OS', 'OT',
        'OU', 'OV', 'OW', 'OX', 'YA', 'YB', 'YC', 'YD', 'YE', 'YG',
        'YH', 'YJ', 'YK', 'YM', 'YN', 'YO', 'YP', 'YQ', 'YR', 'YT',
        'YU', 'YV', 'YW', 'YZ',
    ], "grib"))
    ttaaii_liste.update(dict.fromkeys([
        'IN', 'IO', 'IP', 'IS', 'IT', 'IU', 'IX', 'JN', 'JO', 'JP',
        'JS', 'JT', 'JU', 'JX', 'PP','PQ','PG','QP','QQ'
    ], "bufr/t4"))
    # ttaaii_liste.update(dict.fromkeys([
    #     'DA', 'DB', 'DC', 'DD', 'DE', 'DG', 'DH', 'DJ', 'DK', 'DM',
    #     'DN', 'DO', 'DP', 'DQ', 'DR', 'DT', 'DU', 'DV', 'DW', 'DZ',
    #     'GA', 'GB', 'GC', 'GD', 'GE', 'GG', 'GH', 'GJ', 'GK', 'GM',
    #     'GN', 'GO', 'GP', 'GQ', 'GR', 'GT', 'GU', 'GV', 'GW', 'GZ',
    #     'HA', 'HB', 'HC', 'HD', 'HE', 'HG', 'HH', 'HJ', 'HK', 'HM',
    #     'HN', 'HO', 'HP', 'HQ', 'HR', 'HT', 'HU', 'HV', 'HW', 'HZ',
    #     'YA', 'YB', 'YC', 'YD', 'YE', 'YG', 'YH', 'YJ', 'YK', 'YM',
    #     'YN', 'YO', 'YP', 'YQ', 'YR', 'YT', 'YU', 'YV', 'YW', 'YZ',
    #     'IN', 'IO', 'IP', 'IS', 'IT', 'IU', 'IX', 'JN', 'JO', 'JP',
    #     'JS', 'JT', 'JU', 'JX', 'OD', 'OE', 'OF', 'OG', 'OH', 'OI',
    #     'OQ', 'OR', 'OS', 'OT', 'OU', 'OV', 'OW', 'OX', 'EC', 'EF', 
    #     'EI', 'ES', 'EV', 'EW', 'EY', 'EZ', 'PA', 'PB', 'PC', 'PD', 
    #     'PE', 'PF', 'PG', 'PH', 'PI', 'PJ', 'PK', 'PL', 'PM', 'PN',
    #     'PO', 'PP', 'PQ', 'PR', 'PS', 'PT', 'PU', 'PV', 'PW', 'PX',
    #     'PY', 'PZ', 'QA', 'QB', 'QC', 'QD', 'QE', 'QF', 'QG', 'QH',
    #     'QI', 'QJ', 'QK', 'QL', 'QM', 'QN', 'QO', 'QP', 'QQ', 'QR',
    #     'QS', 'QT', 'QU', 'QV', 'QW', 'QX', 'QY', 'QZ', 'LA', 'LC',
    #     'LK', 'LP', 'LS', 'LT', 'LU', 'LV', 'LW', 'LY'
    # ], "fichier"))
    return ttaaii_liste.get(ttaaii, "fichier")