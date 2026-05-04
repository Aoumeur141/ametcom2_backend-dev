from shapely.geometry import Point, Polygon, LineString
import json
import re
import xml.etree.cElementTree as ET
import uuid
import datetime
import xml.dom.minidom




INTENSITY_CHANGE_DICT = {
    "INTSF" : "INTENSIFY" ,
    "WKN" : "WEAKEN" ,
    "NC" : "NO_CHANGE" ,
}

DIRECTIONS_DICT = {
    "N" : "0.0",
    "NNE" : "22.5",
    "NE" : "45.0",
    "ENE" : "67.5", 
    "E" : "90.0",
    "ESE" : "112.5" ,
    "SE" : "135.0",
    "SSE" : "157.5" ,
    "S" : "180.0",
    "SSW" : "202.5",
    "SW" : "225.0",
    "WSW" : "247.5",
    "W" : "270.0",
    "WNW" : "292.5" ,
    "NW" : "315.0" ,
    "NNW" : "337.5",
}




def from_DegMin_to_DecDeg (pt) :
    # Conversion de degrés,minutes en degrés décimaux
    # Renvoie la valeur en str si elle est correcte, "POSITION NOT FOUND" dans le cas contraire

    pos_txt = 0
    ind = 1
    pt_match = re.match("(N|S)([0-9]{2})([0-9]{2}){0,1}", pt)
    if (pt_match) :
        if (pt_match.group(1) == "S") :
            ind = -1
        if (pt_match.group(3) == None ) :
            min = 0
        else :
            min = int(pt_match.group(3))
        pos_txt = ind * (int(pt_match.group(2)) + min/60)
    else :
        pt_match = re.match("(W|E)([0-9]{3})([0-9]{2}){0,1}", pt)
        if (pt_match) :
            if (pt_match.group(1) == "W") :
                ind = -1
            if (pt_match.group(3) == None ) :
                min = 0
            else :
                min = int(pt_match.group(3))
            pos_txt = ind * (int(pt_match.group(2)) + min/60)
        else : 
            pos_txt = "POSITION NOT FOUND"
    return pos_txt


def line_equation_from_points (pt1, pt2) :
    # Trouver l'équation de la droite y=a*x + b passant par 2 Points (pt1, pt2)
    # Renvoie les valeurs de a et b 

    x1, y1 = pt1
    x2, y2 = pt2
    if ((x1 == x2) and (y1 == y2)) :
        a = None
        b = None
        return a,b
    if (x1 == x2) :
        return x1, None
    else :
        a = (y1 - y2)/(x1 - x2)
    b = y1 - a*x1
    return a,b


def point_coords_y_from_line_equation (a, b, x) :
    # Calculer l'image y de x par rapport à la droite y = a*x + b

    return (a*x + b)


def point_coords_x_from_line_equation (a, b, y) :
    # Calculer l'antécédent x de l'image y par rapport à la droite y = a*x + b 

    if (a != 0) :
        return ((y-b)/a)
    else :
        return (None)


def get_max_line_from_equation (a,b, xminfir, xmaxfir) :
    # Trouver les images des limites de la FIR par rapport à la droite y = a*x + b 
    # Calculer l'image y1 et y2 de xminfir et xmaxfir respectivement

    y1 = a * xminfir + b
    y2 = a * xmaxfir + b

    pt1 = (xminfir,y1)
    pt2 = (xmaxfir, y2)
    return pt1, pt2


def build_polygon_from_file_coords(file_name) :
    # Récupérer les coordonnées de la FIR d'Algerie dans un polygone à partir d'un fichier

    with open(file_name) as json_file:
        data = json.load(json_file)
    coords =data["features"][0]["geometry"]["coordinates"]
    polygon = Polygon(coords)
    return polygon,coords


def minmax_coords_FIR_DAAA() :
    # Renvoie les coordonnées du rectangle contenant la FIR d'Algerie (DAAA)
    # xmin&max et ymin&max coords

    xminfir = -10
    xmaxfir = 15
    yminfir = 15
    ymaxfir = 40
    return xminfir,xmaxfir,yminfir,ymaxfir


def create_intersection_polygon(pt1,pt2,pos = "N") :
    # Renvoie une liste de coordonnées du polygone (liste de polygones) résultante de l'intersection entre la FIR d'ALGERIE et la ligne des deux points pt1, pt2 selon la position pos (N,S,W,E)
    
    vertical_line = False
    #DAAA FIR coordinates
    poly, coords = build_polygon_from_file_coords('sigmet_codes/FIR_DAAA/DAAA_FIR.json')

    #min&max coords of DAAA FIR
    xminfir,xmaxfir,yminfir,ymaxfir = minmax_coords_FIR_DAAA()
    if(pt1[0] == pt2[0]) :
        vertical_line = True 
        p1 = (pt1[0],yminfir )
        p2 = (pt1[0],ymaxfir )
    else :
        a,b = line_equation_from_points(pt1,pt2)
        if ((a==None) or (b==None)) :
            return None
        else :
            p1, p2 = get_max_line_from_equation (a,b, xminfir, xmaxfir)
    p1 = Point(p1)
    p2 = Point(p2)
    line_a = LineString([p1, p2])
    intersection = line_a.intersection(poly)
    if ((isinstance(intersection, LineString)) and (not(intersection.is_empty))) :
        p1,p2 = intersection.coords
        if (p1[0]> p2[0]) :
            xmin = [p2[0], p2[1]]
            xmax = [p1[0], p1[1]]
        else :
            xmin = [p1[0], p1[1]]
            xmax = [p2[0], p2[1]]
        if (p1[1]> p2[1]) :
            ymin = [p2[0], p2[1]]
            ymax = [p1[0], p1[1]]
        else :
            ymin = [p1[0], p1[1]]
            ymax = [p2[0], p2[1]]
        i = 0 
        polygon_list = []
        # possible pos N|NE|E|SE|S|SW|W|NW
        # pos == "N"
        if (pos == "N") :                   #North
            while (i< len(coords)-1) :
                if (vertical_line) :
                    y = coords[i][1]
                    yprec = coords[i-1][1]
                else : 
                    y = point_coords_y_from_line_equation(a,b,coords[i][0])
                    yprec = point_coords_y_from_line_equation(a,b,coords[i-1][0])
                if (coords[i][1] >= y ) :
                    if (coords[i-1][1] < yprec) :
                        polygon_list.append(xmax)
                    polygon_list.append(coords[i])
                else :
                    if (coords[i-1][1] >= yprec) :
                        polygon_list.append(xmin)
                i = i+1
            polygon_list.append(polygon_list[0])
            return polygon_list
        elif (pos == "S" ) :                #South
            while (i< len(coords)-1) :
                if (vertical_line) :
                    y = coords[i][1]
                    yprec = coords[i-1][1]
                else :
                    y = point_coords_y_from_line_equation(a,b,coords[i][0])
                    yprec = point_coords_y_from_line_equation(a,b,coords[i-1][0])
                if (coords[i][1] <= y ) :
                    if (coords[i-1][1] > yprec) :
                        polygon_list.append(xmin)
                    polygon_list.append(coords[i])
                else :
                    if (coords[i-1][1] <= yprec) :
                        polygon_list.append(xmax)
                i = i+1
            if (polygon_list != []) :
                polygon_list.append(polygon_list[0])
                return polygon_list
            else :
                return None
        elif (pos == "E") :                 #East
            while (i< len(coords)-1) :
                if (vertical_line) :
                    x = p1[0]
                    xprec = p1[0]
                else :
                    x = point_coords_x_from_line_equation(a,b,coords[i][1])
                    if (x == None) :
                        x = coords[i][0]
                    xprec = point_coords_x_from_line_equation(a,b,coords[i-1][1])
                if (xprec == None) :
                    xprec = coords[i-1][0]
                if (coords[i][0] >= x ) :
                    if (coords[i-1][0] < xprec) :
                        polygon_list.append(ymin)
                    polygon_list.append(coords[i])
                else :
                    if (coords[i-1][0] >= xprec) :
                        polygon_list.append(ymax)
                i = i+1
            if (polygon_list != []) :
                polygon_list.append(polygon_list[0])
                return polygon_list
            else :
                return None
        elif (pos == "W") :                 #West
            while (i< len(coords)-1) :
                if (vertical_line) :
                    x = p1[0]
                    xprec = p1[0]
                else :
                    x = point_coords_x_from_line_equation(a,b,coords[i][1])
                    if (x == None) :
                        x = coords[i][0]
                    xprec = point_coords_x_from_line_equation(a,b,coords[i-1][1])
                if (xprec == None) :
                    xprec = coords[i-1][0]
                if (coords[i][0] <= x ) :
                    if (coords[i-1][0] > xprec) :
                        polygon_list.append(ymax)
                    polygon_list.append(coords[i])
                else :
                    if (coords[i-1][0] <= xprec) :
                        polygon_list.append(ymin)
                i = i+1
            polygon_list.append(polygon_list[0])
            return polygon_list
        else : 
            return None
    else : 
        return None


def from_polygone_pointlist_to_txt_iwxxm (polygone_list) :
    # Transformer la liste des points du polygone en str pour insertion dans le IWXXM

    i = 0 
    txt = ""
    while (i < len(polygone_list)) :
        pt = polygone_list[i]
        txt = txt + str(pt[1]) + " " + str(pt[0]) + " "
        i = i+1
    return txt


# def convert_sigmet(input_file_path, output_file_folder_path) :
#     # Conversion d'un bulletin SIGMET en IWXXM à partir d'un fichier JSON contenant le bulletin décodé

#     with open(input_file_path) as json_file:
#         data = json.load(json_file)
#     today = datetime.datetime.now(datetime.timezone.utc)
#     if (data["FIRST LINE"]["TYPE"] == "WS SIGMET") : 
#         root, filename = convert_WS_sigmet(data, today)
#     elif (data["FIRST LINE"]["TYPE"] == "WS CNL SIGMET") :
#         root, filename = convert_WSCNL_sigmet(data)
    
#     filename += "_" + str(uuid.uuid4())
#     xml_file = open(output_file_folder_path + filename, "w")
#     xml_string = str(ET.tostring(root))

#     xml_string = xml_string[2:-1]
#     dom = xml.dom.minidom.parseString(xml_string)
#     pretty_xml_as_string = dom.toprettyxml()
#     pretty_xml_as_string = pretty_xml_as_string.replace(
#         '<?xml version="1.0" ?>', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
#     )
#     xml_file.write(pretty_xml_as_string)


def convert_sigmet_compilation(data, output_file_folder_path, header_compilation) : 
    # Conversion d'un bulletin SIGMET en IWXXM à partir d'un dictionnaire contenant le bulletin décodé data

    today = datetime.datetime.now(datetime.timezone.utc)
    if (data["FIRST LINE"]["TYPE"] == "WS SIGMET") : 
        root, filename = convert_WS_sigmet(data, today)
    elif (data["FIRST LINE"]["TYPE"] == "WS CNL SIGMET") :
        root, filename = convert_WSCNL_sigmet(data)
    elif (data["FIRST LINE"]["TYPE"] == "WV SIGMET") : 
        root, filename = convert_WV_sigmet(data, today) # TODO continuer la conversion en IWXXM 
    # elif (data["FIRST LINE"]["TYPE"] == "WV CNL SIGMET") :
    #     root, filename = convert_WVCNL_sigmet(data)
    filename += "_" + str(uuid.uuid4())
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


def convert_WS_sigmet (data, today) :
    # Conversion d'un bulletin SIGMET WS en IWXXM à partir d'un dictionnaire contenant le bulletin décodé data

    time_begin_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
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


    doc_root = ET.SubElement(root, "collect:meteorologicalInformation")
    doc_root = ET.SubElement(doc_root, "iwxxm:SIGMET")
    doc_root.set("isCancelReport", "false")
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
    doc_root.set("reportStatus", "NORMAL") 
    doc_root.set("permissibleUsage", "NON-OPERATIONAL") 
    doc_root.set("translatedBulletinID", 
                    data["HEADER"]["T1T2"]+
                    data["HEADER"]["A1A2"]+ 
                    data["HEADER"]["NUMBER"]+ 
                    data["HEADER"]["CCCC"]+ 
                    data["HEADER"]["DATE"]["DAY"]+ 
                    data["HEADER"]["DATE"]["TIME"]["HH"]+ 
                    data["HEADER"]["DATE"]["TIME"]["MM"])
    doc_root.set("translatedBulletinReceptionTime", time_begin_convert_sigmet+"Z")
    doc_root.set("translationCentreDesignator", "DAMM")
    doc_root.set("translationCentreName", "ALGER")
    doc = ET.SubElement(doc_root, "iwxxm:issueTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    doc.text =  data["HEADER"]["DATE"]["YEAR"] + "-" + \
                data["HEADER"]["DATE"]["MOUNTH"] + "-" + \
                data["HEADER"]["DATE"]["DAY"] + "T" +\
                data["HEADER"]["DATE"]["TIME"]["HH"] + ":" + data["HEADER"]["DATE"]["TIME"]["MM"] + ":00Z"
    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesUnit")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"] + " FIC"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "FIC"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"]

    doc = ET.SubElement(doc_root, "iwxxm:originatingMeteorologicalWatchOffice")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"] + " MWO"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "MWO"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"]
    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesRegion")
    doc = ET.SubElement(doc, "aixm:Airspace")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:AirspaceTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:type")
    if (data["SECOND LINE"]["FIR/CTA TYPE"] == "FIR/UIR") : 
        doc1.text = "OTHER:FIR_UIR"
    else :
        doc1.text = data["SECOND LINE"]["FIR/CTA TYPE"]
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["SECOND LINE"]["CCCC"]
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["SECOND LINE"]["FIR/CTA NAME"]
    doc = ET.SubElement(doc_root, "iwxxm:sequenceNumber")
    doc.text = data["FIRST LINE"]["ORDER_NUMBER"]
    doc = ET.SubElement(doc_root, "iwxxm:validPeriod")
    doc = ET.SubElement(doc, "gml:TimePeriod")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:beginPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["FROM"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"] + ":00Z"
    doc1 = ET.SubElement(doc, "gml:endPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["TO"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"] + ":00Z"
    doc = ET.SubElement(doc_root, "iwxxm:phenomenon")
    phen = data["SECOND LINE"]["PHENOMENA"]
    phen = phen.replace(" ", "_")
    doc.set("xlink:href", "http://codes.wmo.int/49-2/SigWxPhenomena/"+phen)
    doc = ET.SubElement(doc_root, "iwxxm:analysis")
    doc = ET.SubElement(doc, "iwxxm:SIGMETEvolvingConditionCollection")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    if (data["SECOND LINE"]["OBS/FCST INDICATOR"] == "FCST") :
        ind = "FORECAST"
    else : 
        ind = "OBSERVATION"
    doc.set("timeIndicator", ind)
    doc1 = ET.SubElement(doc, "iwxxm:phenomenonTime")
    if ((data["SECOND LINE"]["AT"] == "") or (data["SECOND LINE"]["AT"] == None )) : 
        doc1.set("nilReason", "http://codes.wmo.int/common/nil/missing")
    else :
        doc1 = ET.SubElement(doc1, "gml:TimeInstant")
        doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
        doc1 = ET.SubElement(doc1, "gml:timePosition")
        at = re.match(".*([0-2][0-9][0-5][0-9])",data["SECOND LINE"]["AT"])
        doc1.text =data["HEADER"]["DATE"]["YEAR"] + "-"+ data["HEADER"]["DATE"]["MOUNTH"] + "-"+ data["HEADER"]["DATE"]["DAY"] + "T" + at.group(1)[:2] + ":" + at.group(1)[2:] + ":00Z"
    doc1 = ET.SubElement(doc, "iwxxm:member")
    doc2 = ET.SubElement(doc1, "iwxxm:SIGMETEvolvingCondition")
    doc2.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc2.set("intensityChange", INTENSITY_CHANGE_DICT[data["SECOND LINE"]["INTENCITY CHANGES"]])

    doc3 = ET.SubElement(doc2,"iwxxm:geometry")
    doc3 = ET.SubElement(doc3,"aixm:AirspaceVolume")
    doc3.set("gml:id", "uuid." + str(uuid.uuid1()))
    
    if data["SECOND LINE"]["FLIGHT LEVEL"] != "" :
        IWXXM_flight_level(data["SECOND LINE"]["FLIGHT LEVEL"],doc3)

    valid,position = check_pos_WI(data["SECOND LINE"]["LOCATION"])
    if (valid) :
        IWXXM_pos_WI(position,doc3)
    else :
        valid,position = check_pos_LINE(data["SECOND LINE"]["LOCATION"])
        if (valid) :
            IWXXM_pos_LINE(position, doc3)
        else :
            valid, position = check_pos_VERTICAL_AND_HORIZONTAL_LINE(data["SECOND LINE"]["LOCATION"])
            if (valid) :
                IWXXM_pos_VERTICAL_AND_HORIZONTAL_LINE(position, doc3)
            else :
                valid, position = check_pos_VERTICAL_OR_HORIZONTAL_LINE(data["SECOND LINE"]["LOCATION"])
                if (valid) :
                    IWXXM_pos_VERTICAL_OR_HORIZONTAL_LINE(position, doc3)
                else :
                    valid, position = check_pos_POINTCircle(data["SECOND LINE"]["LOCATION"])
                    if (valid) :
                        IWXXM_pos_POINTCircle(position, doc3)
    

    mov_match = re.match("MOV( N| NNE| NE| ENE| E| ESE| SE| SSE| S| SSW| SW| WSW| W| WNW| NW| NNW){0,1}" , data["SECOND LINE"]["MOVEMENT"])
    if (mov_match) : 
        if (mov_match.group(1) != None) :
            doc3 = ET.SubElement(doc2,"iwxxm:directionOfMotion")
            doc3.set("uom", "deg")
            doc3.text = DIRECTIONS_DICT[mov_match.group(1)[1:]]
        speed = re.match(".*([0-9]{1,2})(KT|KMH)", data["SECOND LINE"]["MOVEMENT"])
        if (speed) :
            doc3 = ET.SubElement(doc2,"iwxxm:speedOfMotion")
            doc3.set("uom", "[kn_i]")
            doc3.text = speed.group(1)
    
    if (data["SECOND LINE"]["INTENDED LOCATION"] != "") :
        convert_intended_loc_WS_sigmet(doc_root, data["SECOND LINE"]["INTENDED LOCATION"], today, data["FIRST LINE"]["VALIDITY"]["TO"])
    
    time_end_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    doc_root.set("translationTime",time_end_convert_sigmet + "Z")
    doc_root.set("gml:id", "uuid." + str(uuid.uuid1()))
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
                data["HEADER"]["CCCC"] + \
                data["HEADER"]["DATE"]["YEAR"] + \
                data["HEADER"]["DATE"]["MOUNTH"] +  \
                data["HEADER"]["DATE"]["DAY"] + \
                data["HEADER"]["DATE"]["TIME"]["HH"] + \
                data["HEADER"]["DATE"]["TIME"]["MM"] + "00"
    # doc.text = file_name + ".xml"
    doc.text = file_name
    return root, file_name


def convert_intended_loc_WS_sigmet (doc, data,today, valid_time) :
    # Conversion de la localisation du phénomène présent dans la 2eme ligne du SIGMET
     
    doc = ET.SubElement(doc, "iwxxm:forecastPositionAnalysis")
    doc = ET.SubElement(doc, "iwxxm:SIGMETPositionCollection")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "iwxxm:phenomenonTime")
    doc1 = ET.SubElement(doc1, "gml:TimeInstant")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc1, "gml:timePosition")
    doc1.text = today.strftime("%Y-%m") + "-"+  valid_time["DAY"] + "T" + valid_time["TIME"]["HH"] + ":" + valid_time["TIME"]["MM"] + ":00Z"

    intended_loc = re.findall(  r"("+         
                                "(WI ((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1} (- ){0,1})+((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1}))"+
                                "|"+
                                "((N OF|NE OF|E OF|SE OF|S OF|SW OF|W OF|NW OF) LINE (((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1} (- ){0,1})+(N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1}))"+
                                "|"+
                                "((N|S) OF (N|S)[0-9]{2}([0-9]{2}){0,1} AND (E|W) OF (W|E)[0-9]{3}([0-9]{2}){0,1})"+
                                "|"+
                                "(((N|S) OF (N|S)[0-9]{2}([0-9]{2}){0,1})|((E|W) OF (W|E)[0-9]{3}([0-9]{2}){0,1}))"+
                                "|"+
                                "((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1})"+
                                ")" 
                                ,data)
    i = 0
    while (i< len(intended_loc)) :
        print (intended_loc[i][0])
        doc1 = ET.SubElement(doc, "iwxxm:member")
        doc1 = ET.SubElement(doc1, "iwxxm:SIGMETPosition")
        doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
        doc1.set("approximateLocation" , "true")
        doc1 = ET.SubElement(doc1,"iwxxm:geometry")
        doc1 = ET.SubElement(doc1,"aixm:AirspaceVolume")
        doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
        valid,position = check_pos_WI(intended_loc[i][0])
        if (valid) :
            IWXXM_pos_WI(position,doc1)
        else :
            valid,position = check_pos_LINE(intended_loc[i][0])
            if (valid) :
                IWXXM_pos_LINE(position, doc1)
            else :
                valid, position = check_pos_VERTICAL_AND_HORIZONTAL_LINE(intended_loc[i][0])
                if (valid) :
                    IWXXM_pos_VERTICAL_AND_HORIZONTAL_LINE(position, doc1)
                else :
                    valid, position = check_pos_VERTICAL_OR_HORIZONTAL_LINE(intended_loc[i][0])
                    if (valid) :
                        IWXXM_pos_VERTICAL_OR_HORIZONTAL_LINE(position, doc1)
                    else :
                        valid, position = check_pos_POINTCircle(intended_loc[i][0])
                        if (valid) :
                            IWXXM_pos_POINTCircle(position, doc1)
        i= i+1


def convert_WSCNL_sigmet (data) :
    # Conversion d'un bulletin SIGMET CNL WS en IWXXM à partir d'un dictionnaire contenant le bulletin décodé data

    time_begin_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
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


    doc_root = ET.SubElement(root, "collect:meteorologicalInformation")
    doc_root = ET.SubElement(doc_root, "iwxxm:SIGMET")
    doc_root.set("isCancelReport", "true")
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
    doc_root.set("reportStatus", "NORMAL") 
    doc_root.set("permissibleUsage", "NON-OPERATIONAL") 
    doc_root.set("translatedBulletinID", data["HEADER"]["T1T2"]+ data["HEADER"]["A1A2"]+ data["HEADER"]["NUMBER"]+ data["HEADER"]["CCCC"]+ data["HEADER"]["DATE"]["DAY"]+ data["HEADER"]["DATE"]["TIME"]["HH"]+ data["HEADER"]["DATE"]["TIME"]["MM"])
    #qlqs infos du bulletin 
    doc_root.set("translatedBulletinReceptionTime", time_begin_convert_sigmet + "Z")
    doc_root.set("translationCentreDesignator", "DAMM")
    doc_root.set("translationCentreName", "ALGER")
    

    doc = ET.SubElement(doc_root, "iwxxm:issueTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    doc.text =  data["HEADER"]["DATE"]["YEAR"] + "-" + \
                data["HEADER"]["DATE"]["MOUNTH"] + "-" + \
                data["HEADER"]["DATE"]["DAY"] + "T" +\
                data["HEADER"]["DATE"]["TIME"]["HH"] + ":" + data["HEADER"]["DATE"]["TIME"]["MM"] + ":00Z"
    
    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesUnit")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"] + " FIC"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "FIC"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"]

    doc = ET.SubElement(doc_root, "iwxxm:originatingMeteorologicalWatchOffice")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"] + " MWO"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "MWO"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"]


    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesRegion")
    doc = ET.SubElement(doc, "aixm:Airspace")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:AirspaceTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:type")
    if (data["SECOND LINE"]["FIR/CTA TYPE"] == "FIR/UIR") : 
        doc1.text = "OTHER:FIR_UIR"
    else :
        doc1.text = data["SECOND LINE"]["FIR/CTA TYPE"]
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["SECOND LINE"]["CCCC"]
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["SECOND LINE"]["FIR/CTA NAME"]

    doc = ET.SubElement(doc_root, "iwxxm:sequenceNumber")
    doc.text = data["FIRST LINE"]["ORDER_NUMBER"]

    doc = ET.SubElement(doc_root, "iwxxm:validPeriod")
    doc = ET.SubElement(doc, "gml:TimePeriod")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:beginPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["FROM"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"] + ":00Z"
    doc1 = ET.SubElement(doc, "gml:endPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["TO"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"] + ":00Z"
    
    doc =  ET.SubElement(doc_root, "iwxxm:cancelledReportSequenceNumber")
    doc.text = data["SECOND LINE"]["SIGMET ORDER_NUMBER"]

    doc =  ET.SubElement(doc_root, "iwxxm:cancelledReportValidPeriod")
    doc = ET.SubElement(doc, "gml:TimePeriod")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:beginPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["FROM"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"] + ":00Z"
    doc1 = ET.SubElement(doc, "gml:endPosition")
    doc1.text = data["FIRST LINE"]["VALIDITY"]["TO"]["YEAR"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["MOUNTH"] + "-" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"] + ":00Z"
    
    time_end_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
    doc_root.set("translationTime",time_end_convert_sigmet + "Z")
    doc_root.set("gml:id", "uuid." + str(uuid.uuid1()))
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
                data["HEADER"]["CCCC"] + \
                data["HEADER"]["DATE"]["YEAR"] + \
                data["HEADER"]["DATE"]["MOUNTH"] +  \
                data["HEADER"]["DATE"]["DAY"] + \
                data["HEADER"]["DATE"]["TIME"]["HH"] + \
                data["HEADER"]["DATE"]["TIME"]["MM"] + "00"
    # doc.text = file_name +".xml"
    doc.text = file_name
    return root, file_name

def convert_WV_sigmet (data, today):
    time_begin_convert_sigmet = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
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

    doc_root = ET.SubElement(root, "collect:meteorologicalInformation")
    doc_root = ET.SubElement(doc_root, "iwxxm:VolcanicAshSIGMET")
    doc_root.set("isCancelReport", "false")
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
    doc_root.set("reportStatus", "NORMAL") 
    doc_root.set("permissibleUsage", "NON-OPERATIONAL") 
    doc_root.set("translatedBulletinID", 
                    data["HEADER"]["T1T2"]+
                    data["HEADER"]["A1A2"]+ 
                    data["HEADER"]["NUMBER"]+ 
                    data["HEADER"]["CCCC"]+ 
                    data["HEADER"]["DATE"]["DAY"]+ 
                    data["HEADER"]["DATE"]["TIME"]["HH"]+ 
                    data["HEADER"]["DATE"]["TIME"]["MM"])
    
    #qlqs infos du bulletin 
    doc_root.set("translatedBulletinReceptionTime", time_begin_convert_sigmet)
    doc_root.set("translationCentreDesignator", "DAMM")
    doc_root.set("translationCentreName", "ALGER")

    doc = ET.SubElement(doc_root, "iwxxm:issueTime")
    doc = ET.SubElement(doc, "gml:TimeInstant")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "gml:timePosition")
    doc.text =  today.strftime("%Y-%m") + "-"+ \
                data["HEADER"]["DATE"]["DAY"] + "T" +\
                data["HEADER"]["DATE"]["TIME"]["HH"] + ":" + data["HEADER"]["DATE"]["TIME"]["MM"] + ":00Z"
    
    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesUnit")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"] + " FIC"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "FIC"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_ATS"]
    doc = ET.SubElement(doc_root, "iwxxm:originatingMeteorologicalWatchOffice")
    doc = ET.SubElement(doc, "aixm:Unit")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:UnitTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"] + " MWO"
    doc1 = ET.SubElement(doc, "aixm:type")
    doc1.text = "MWO"
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["FIRST LINE"]["CCCC_CVM"]
    doc = ET.SubElement(doc_root, "iwxxm:issuingAirTrafficServicesRegion")
    doc = ET.SubElement(doc, "aixm:Airspace")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc = ET.SubElement(doc, "aixm:timeSlice")
    doc = ET.SubElement(doc, "aixm:AirspaceTimeSlice")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:validTime")
    doc1 = ET.SubElement(doc, "aixm:interpretation")
    doc1.text = "SNAPSHOT"
    doc1 = ET.SubElement(doc, "aixm:type")
    if (data["SECOND LINE"]["FIR/CTA TYPE"] == "FIR/UIR") : 
        doc1.text = "OTHER:FIR_UIR"
    else :
        doc1.text = data["SECOND LINE"]["FIR/CTA TYPE"]
    doc1 = ET.SubElement(doc, "aixm:designator")
    doc1.text = data["SECOND LINE"]["CCCC"]
    doc1 = ET.SubElement(doc, "aixm:name")
    doc1.text = data["SECOND LINE"]["FIR/CTA NAME"]

    doc = ET.SubElement(doc_root, "iwxxm:sequenceNumber")
    doc.text = data["FIRST LINE"]["ORDER_NUMBER"]

    doc = ET.SubElement(doc_root, "iwxxm:validPeriod")
    doc = ET.SubElement(doc, "gml:TimePeriod")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "gml:beginPosition")
    doc1.text = today.strftime("%Y-%m") + "-"+ \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["FROM"]["TIME"]["MM"] + ":00Z"
    doc1 = ET.SubElement(doc, "gml:endPosition")
    doc1.text = today.strftime("%Y-%m") + "-"+  \
                data["FIRST LINE"]["VALIDITY"]["TO"]["DAY"] + "T" + \
                data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["HH"] + ":" + data["FIRST LINE"]["VALIDITY"]["TO"]["TIME"]["MM"] + ":00Z"
    
    doc = ET.SubElement(doc_root, "iwxxm:phenomenon")
    doc.set("xlink:href", "http://codes.wmo.int/49-2/SigWxPhenomena/VA")
    doc = ET.SubElement(doc_root, "iwxxm:analysis")
    doc = ET.SubElement(doc, "iwxxm:VolcanicAshSIGMETEvolvingConditionCollection")
    doc.set("gml:id", "uuid." + str(uuid.uuid1()))
    if (data["SECOND LINE"]["OBS/FCST INDICATOR"] == "FCST") :
        ind = "FORECAST"
    else : 
        ind = "OBSERVATION"
    doc.set("timeIndicator", ind)
    doc.set("volcanoId", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc, "iwxxm:phenomenonTime")
    if ((data["SECOND LINE"]["AT"] == "") or (data["SECOND LINE"]["AT"] == None )) : 
        doc1.set("nilReason", "http://codes.wmo.int/common/nil/missing")
    else :
        doc1 = ET.SubElement(doc1, "gml:TimeInstant")
        doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
        doc1 = ET.SubElement(doc1, "gml:timePosition")
        at = re.match(".*([0-2][0-9][0-5][0-9])",data["SECOND LINE"]["AT"])
        doc1.text = today.strftime("%Y-%m") + "-"+  data["HEADER"]["DATE"]["DAY"] + "T" + at.group(1)[:2] + ":" + at.group(1)[2:] + ":00Z"
#   


def check_pos_WI (content) :
    # Vérifier si la localisation est représentée dans un polygone 

    pos_match = re.match("WI (((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1} (- ){0,1})+((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1}))"
                        , content)
    if (pos_match) :
        return True,pos_match.group(1) 
    else :
        return False, None


def check_pos_LINE (content) :
    # Vérifier si la localisation est représentée selon la position par rapport à une ligne 

    pos_match = re.match("(N|NE|E|SE|S|SW|W|NW) OF LINE (((N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1} (- ){0,1})+(N|S)[0-9]{2}([0-9]{2}){0,1} (W|E)[0-9]{3}([0-9]{2}){0,1})"
                        , content)
    if (pos_match) :
        return True, pos_match.groups()
    else :
        return False, None


def check_pos_VERTICAL_AND_HORIZONTAL_LINE (content) :
    # Vérifier si la localisation est représentée selon la position par rapport à une ligne horizontale et une autre verticale

    pos_match = re.match("(N|S) OF ((N|S)[0-9]{2}([0-9]{2}){0,1}) AND (E|W) OF ((W|E)[0-9]{3}([0-9]{2}){0,1})"
                        , content)
    if (pos_match) :
        return True, pos_match.groups()
    else :
        return False, None


def check_pos_VERTICAL_OR_HORIZONTAL_LINE (content) :
    # Vérifier si la localisation est représentée selon la position par rapport à une ligne horizontale ou une ligne verticale

    pos_match = re.match("((N|S) OF ((N|S)[0-9]{2}([0-9]{2}){0,1})$)|((E|W) OF ((W|E)[0-9]{3}([0-9]{2}){0,1})$)"
                        , content)
    if (pos_match) :
        return True, pos_match.groups()
    else :
        return False, None


def check_pos_POINTCircle (content) :
    # Vérifier si la localisation est représentée selon la position par rapport au centre d'un cercle

    pos_match = re.match("((N|S)[0-9]{2}([0-9]{2}){0,1}) ((W|E)[0-9]{3}([0-9]{2}){0,1})"
                        , content)
    if (pos_match) :
        return True, pos_match.groups()
    else :
        return False, None


def IWXXM_pos_WI (content, doc) :
    # Créer la partie XML de la position du phénomène SIGMET par rapport à un polygone

    doc1 = ET.SubElement(doc,"aixm:horizontalProjection")
    doc1 = ET.SubElement(doc1,"aixm:Surface")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1.set("srsDimension", "2" )
    doc1.set("axisLabels", "Lat Long")
    doc1.set("srsName", "http://www.opengis.net/def/crs/EPSG/0/4326")
    doc1 = ET.SubElement(doc1,"gml:polygonPatches")
    doc1 = ET.SubElement(doc1,"gml:PolygonPatch")
    doc1.set("interpolation","planar")
    doc1 = ET.SubElement(doc1,"gml:exterior")
    doc1 = ET.SubElement(doc1,"gml:LinearRing")
    doc1 = ET.SubElement(doc1,"gml:posList")

    txt = ""
    all_pos = re.findall(r"(((N|S)[0-9]{2}([0-9]{2}){0,1})|((W|E)[0-9]{3}([0-9]{2}){0,1}))", content)
    i=0
    while (i< len(all_pos)) :
        txt = txt + str(from_DegMin_to_DecDeg (all_pos[i][0])) + " "
        i = i+1
    doc1.text = txt


def IWXXM_pos_LINE (content, doc) :
    # Créer la partie XML de la position du phénomène SIGMET par rapport à un multi-lignes

    doc1 = ET.SubElement(doc,"aixm:horizontalProjection")
    doc1 = ET.SubElement(doc1,"aixm:Surface")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1.set("srsDimension", "2" )
    doc1.set("axisLabels", "Lat Long")
    doc1.set("srsName", "http://www.opengis.net/def/crs/EPSG/0/4326")
    doc1 = ET.SubElement(doc1,"gml:polygonPatches")
    doc1 = ET.SubElement(doc1,"gml:PolygonPatch")
    doc1.set("interpolation","planar")
    doc1 = ET.SubElement(doc1,"gml:exterior")
    doc1 = ET.SubElement(doc1,"gml:LinearRing")
    doc1 = ET.SubElement(doc1,"gml:posList")
    line = content[1]
    line_match = re.match("((N|S)[0-9]{2}([0-9]{2}){0,1}) ((W|E)[0-9]{3}([0-9]{2}){0,1}) (- ){0,1}((N|S)[0-9]{2}([0-9]{2}){0,1}) ((W|E)[0-9]{3}([0-9]{2}){0,1})",line)
    pt1 = (from_DegMin_to_DecDeg(line_match.group(4)),from_DegMin_to_DecDeg(line_match.group(1)))
    pt2 = (from_DegMin_to_DecDeg(line_match.group(11)),from_DegMin_to_DecDeg(line_match.group(8)))
    if ((content[0]== "N") or (content[0]== "NE") or (content[0]== "NW")) :
        pos = "N"
    elif ((content[0]== "S") or (content[0]== "SE") or (content[0]== "SW")) :
        pos = "S"
    else : 
        pos = content[0]
    poly = create_intersection_polygon(pt1,pt2,pos)
    if (poly != None):
        doc1.text = from_polygone_pointlist_to_txt_iwxxm(poly)


def IWXXM_pos_VERTICAL_AND_HORIZONTAL_LINE (content, doc) :
    # Créer la partie XML de la position du phénomène SIGMET par rapport à une ligne horizontale et une autre verticale

    doc1 = ET.SubElement(doc,"aixm:horizontalProjection")
    doc1 = ET.SubElement(doc1,"aixm:Surface")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1.set("srsDimension", "2" )
    doc1.set("axisLabels", "Lat Long")
    doc1.set("srsName", "http://www.opengis.net/def/crs/EPSG/0/4326")
    doc1 = ET.SubElement(doc1,"gml:polygonPatches")
    doc1 = ET.SubElement(doc1,"gml:PolygonPatch")
    doc1.set("interpolation","planar")
    doc1 = ET.SubElement(doc1,"gml:exterior")
    doc1 = ET.SubElement(doc1,"gml:LinearRing")
    doc1 = ET.SubElement(doc1,"gml:posList")
    pos = content[0]
    pt1 = (0.0,from_DegMin_to_DecDeg(content[1]))
    pt2 = (1.0,from_DegMin_to_DecDeg(content[1]))
    poly_hor = create_intersection_polygon(pt1,pt2,pos)
    pos = content[4]
    pt1 = (from_DegMin_to_DecDeg(content[5]),0.0)
    pt2 = (from_DegMin_to_DecDeg(content[5]),1.0)
    poly_ver = create_intersection_polygon(pt1,pt2,pos)
    p1 = Polygon(poly_hor)
    p2 = Polygon(poly_ver)
    polygon_intersection = p1.intersection(p2)
    if (not(polygon_intersection.is_empty)) :
        polygon_intersection = list(zip(*polygon_intersection.exterior.coords.xy))
        doc1.text = from_polygone_pointlist_to_txt_iwxxm(polygon_intersection)


def IWXXM_pos_VERTICAL_OR_HORIZONTAL_LINE (content, doc):
    # Créer la partie XML de la position du phénomène SIGMET par rapport à une ligne horizontale ou une ligne verticale

    doc1 = ET.SubElement(doc,"aixm:horizontalProjection")
    doc1 = ET.SubElement(doc1,"aixm:Surface")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1.set("srsDimension", "2" )
    doc1.set("axisLabels", "Lat Long")
    doc1.set("srsName", "http://www.opengis.net/def/crs/EPSG/0/4326")
    doc1 = ET.SubElement(doc1,"gml:polygonPatches")
    doc1 = ET.SubElement(doc1,"gml:PolygonPatch")
    doc1.set("interpolation","planar")
    doc1 = ET.SubElement(doc1,"gml:exterior")
    doc1 = ET.SubElement(doc1,"gml:LinearRing")
    doc1 = ET.SubElement(doc1,"gml:posList")
    if (content[0]) :
        pt1 = (0.0,from_DegMin_to_DecDeg(content[2]))
        pt2 = (1.0,from_DegMin_to_DecDeg(content[2]))
        pos = content[1]
    elif (content[5]) :
        pt1 = (from_DegMin_to_DecDeg(content[7]),0.0)
        pt2 = (from_DegMin_to_DecDeg(content[7]),1.0)
        pos = content[6]
    poly = create_intersection_polygon(pt1,pt2,pos)
    if (poly != None):
        doc1.text = from_polygone_pointlist_to_txt_iwxxm(poly)


def IWXXM_pos_POINTCircle (content,doc) :
    # Créer la partie XML de la position du phénomène SIGMET par rapport au point centre d'un cercle

    doc1 = ET.SubElement(doc,"aixm:horizontalProjection")
    doc1 = ET.SubElement(doc1,"aixm:Surface")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1.set("srsDimension", "2" )
    doc1.set("axisLabels", "Lat Long")
    doc1.set("srsName", "http://www.opengis.net/def/crs/EPSG/0/4326")
    doc1 = ET.SubElement(doc1,"gml:polygonPatches")
    doc1 = ET.SubElement(doc1,"gml:PolygonPatch")
    doc1.set("interpolation","planar")
    doc1 = ET.SubElement(doc1,"gml:exterior")
    doc1 = ET.SubElement(doc1,"gml:Ring")
    doc1 = ET.SubElement(doc1,"gml:curveMember")
    doc1 = ET.SubElement(doc1,"gml:Curve")
    doc1.set("gml:id", "uuid." + str(uuid.uuid1()))
    doc1 = ET.SubElement(doc1,"gml:segments")
    doc1 = ET.SubElement(doc1,"gml:CircleByCenterPoint")
    doc1.set("numArc", "1")
    doc2 = ET.SubElement(doc1,"gml:pos")
    doc2.text = str(from_DegMin_to_DecDeg(content[0])) + " " + str(from_DegMin_to_DecDeg(content[3]))
    doc2 = ET.SubElement(doc1,"gml:radius")
    doc2.set("uom", "km")
    doc2.text = "0"


def IWXXM_flight_level (content, doc) :
    # Créer la partie XML de du niveau de vol

    flvl_match = re.match("FL([0-9]{3})/([0-9]{3})$", content)
    if (flvl_match) :
        doc1 = ET.SubElement(doc,"aixm:upperLimit")
        doc1.set("uom", "FL")
        doc1.text = flvl_match.group(2)
        doc1 = ET.SubElement(doc,"aixm:upperLimitReference")
        doc1.text = "STD"
        doc1 = ET.SubElement(doc,"aixm:lowerLimit")
        doc1.set("uom", "FL")
        doc1.text = flvl_match.group(1)
        doc1 = ET.SubElement(doc,"aixm:lowerLimitReference")
        doc1.text = "STD"
    else:
        flvl_match = re.match("(TOP ){0,1}FL([0-9]{3})$", content)
        if (flvl_match) :
            doc1 = ET.SubElement(doc,"aixm:upperLimit")
            doc1.set("uom", "FL")
            doc1.text = flvl_match.group(2)
            doc1 = ET.SubElement(doc,"aixm:upperLimitReference")
            doc1.text = "STD"
            if (flvl_match.group(1) == None) :
                doc1 = ET.SubElement(doc,"aixm:lowerLimit")
                doc1.set("uom", "FL")
                doc1.text = flvl_match.group(2)
                doc1 = ET.SubElement(doc,"aixm:lowerLimitReference")
                doc1.text = "STD"
        else :
            flvl_match = re.match("SFC/FL([0-9]{3})$", content)
            if (flvl_match) :
                doc1 = ET.SubElement(doc,"aixm:upperLimit")
                doc1.set("uom", "FL")
                doc1.text = flvl_match.group(1)
                doc1 = ET.SubElement(doc,"aixm:upperLimitReference")
                doc1.text = "STD"
                doc1 = ET.SubElement(doc,"aixm:lowerLimit")
                doc1.set("uom", "FL")
                doc1.text = "GND"
                doc1 = ET.SubElement(doc,"aixm:lowerLimitReference")
                doc1.text = "SFC"
            else :
                flvl_match = re.match("SFC/([0-9]{1,4})(FT|M)$", content)
                if (flvl_match) :
                    doc1 = ET.SubElement(doc,"aixm:upperLimit")
                    doc1.set("uom", flvl_match.group(2) )
                    doc1.text = flvl_match.group(1)
                    doc1 = ET.SubElement(doc,"aixm:upperLimitReference")
                    doc1.text = "STD"
                    doc1 = ET.SubElement(doc,"aixm:lowerLimit")
                    doc1.set("uom", flvl_match.group(2))
                    doc1.text = "GND"
                    doc1 = ET.SubElement(doc,"aixm:lowerLimitReference")
                    doc1.text = "SFC"
                else :
                    flvl_match = re.match("ABV FL([0-9]{3})$", content)
                    if (flvl_match) :
                        doc1 = ET.SubElement(doc,"aixm:upperLimit")
                        doc1.set("uom", "OTHER")
                        doc1.set("xsi:nil", "true")
                        doc1.set("nilReason", "unknown")
                        doc1 = ET.SubElement(doc,"aixm:lowerLimit")
                        doc1.set("uom", "FL")
                        doc1.text = flvl_match.group(1)
                        doc1 = ET.SubElement(doc,"aixm:lowerLimitReference")
                        doc1.text = "STD"
                    else :
                        flvl_match = re.match("TOP ABV FL([0-9]{3})$", content)
                        if (flvl_match) :
                            doc1 = ET.SubElement(doc,"aixm:upperLimit")
                            doc1.set("uom", "FL")
                            doc1.text = flvl_match.group(1)
                            doc1 = ET.SubElement(doc,"aixm:upperLimitReference")
                            doc1.text = "STD"
                            doc1 = ET.SubElement(doc,"aixm:maximumLimit")
                            doc1.set("uom", "OTHER")
                            doc1.set("xsi:nil", "true")
                            doc1.set("nilReason", "unknown")

                          