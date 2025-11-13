import pandas as pd
import tkinter as tk
from tkinter import ttk
from pandastable import Table, TableModel
from pandas import DataFrame
import pymssql
import socket
from getmac import get_mac_address
from datetime import timedelta, datetime
from tkcalendar import DateEntry
import serial

db_connected = False
pc_name = socket.gethostname()
print(pc_name)
terminal = []
chemical_show_and_order = []
lock_status = False
latest_record_time = 0 #record the last data
previous_new_df = []
previous_df = []
ser = None
column_before_chemical_count = 0
previously_clicked_row = 0
current_biggest_id = 0
previous_biggest_id = 0

def insert_data():
    global cursor
    global db_connected
    global pc_name
    global conn
    global terminal_chemical_list_string
    global terminal_chemical_list
    global latest_record_time
    global previous_df
    global previous_new_df
    global column_before_chemical_count
    global first_insert_query
    global previously_clicked_row

    try:
        if pc_name == "Main Terminal QA Lab":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, Machine, Program, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' ORDER BY Sample_Date DESC"
        elif pc_name == "Scrap Cabin":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' AND (Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%') ORDER BY Sample_Date DESC"
        elif pc_name == "Arc Furnace":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' AND (Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%') ORDER BY Sample_Date DESC"
        elif pc_name == "Ladle Furnace":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' AND (Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' OR Sample_ID LIKE 'CCM%' OR Sample_ID LIKE 'BILLET%' OR Sample_ID LIKE 'TUNDISH%') ORDER BY Sample_Date DESC"
        elif pc_name == "CCM":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' AND (Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' OR Sample_ID LIKE 'CCM%' OR Sample_ID LIKE 'BILLET%' OR Sample_ID LIKE 'TUNDISH%') ORDER BY Sample_Date DESC"
        elif pc_name == "Test Device":
            insert_data_query = f"SELECT Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_Date > '{latest_record_time}' AND (Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%') ORDER BY Sample_Date DESC"
        
        first_data_df = pd.read_sql(insert_data_query, conn)
        
        if len(first_data_df.index):
            #update the time for latest record
            latest_record_time = first_data_df.loc[0, "Sample Date"]
            print(first_data_df.loc[0, "Sample ID"])
            #load data into top table
            top_table.model.df = first_data_df
            top_table.resetColors()
            for i in range(len(first_data_df)):
                #color sample id
                if first_data_df.loc[i, "Sample ID"].startswith("ARC FUR"):
                    top_table.setRowColors(rows=i, clr='pink', cols=[1])
                if first_data_df.loc[i, "Sample ID"].startswith("LAD FUR") or first_data_df.loc[i, "Sample ID"].startswith("LAD TOP"):
                    top_table.setRowColors(rows=i, clr='lime', cols=[1])
                if first_data_df.loc[i, "Sample ID"].startswith("BILLET"):
                    top_table.setRowColors(rows=i, clr='royalblue', cols=[1])
                if first_data_df.loc[i, "Sample ID"].startswith("TUNDISH"):
                    top_table.setRowColors(rows=i, clr='orange', cols=[1])
                #color exceed range
                if quality_list.get(first_data_df.loc[i, "Quality"]):
                    compare_dict = quality_list[first_data_df.loc[i, "Quality"]]
                    if compare_dict:
                        for index in range(len(terminal_chemical_list)):
                            too_high_list = []
                            too_low_list = []
                            upper_limit = -1
                            lower_limit = -1
                            if compare_dict.get(terminal_chemical_list[index]):
                                if compare_dict[terminal_chemical_list[index]][0]:
                                    lower_limit = float(compare_dict[terminal_chemical_list[index]][0])
                                if compare_dict[terminal_chemical_list[index]][1]:
                                    upper_limit = float(compare_dict[terminal_chemical_list[index]][1])
                            elif compare_dict.get("Cu10Sn") and terminal_chemical_list[index] == "Cu+10Sn":
                                if compare_dict["Cu10Sn"][0]:
                                    lower_limit = float(compare_dict["Cu10Sn"][0])
                                if compare_dict["Cu10Sn"][1]:
                                    upper_limit = float(compare_dict["Cu10Sn"][1])
                            elif compare_dict.get("CuNiCr") and terminal_chemical_list[index] == "Cu+Cr+Ni":
                                if compare_dict["CuNiCr"][0]:
                                    lower_limit = float(compare_dict["CuNiCr"][0])
                                if compare_dict["CuNiCr"][1]:
                                    upper_limit = float(compare_dict["CuNiCr"][1])
                            if (len(first_data_df.loc[i, terminal_chemical_list[index]])) == 0:
                                pass
                            elif upper_limit == -1 and lower_limit == -1:
                                pass
                            elif upper_limit == -1 and lower_limit != -1:
                                if float(first_data_df.loc[i, terminal_chemical_list[index]]) > lower_limit:
                                    pass
                                else:
                                    too_low_list.append(index+column_before_chemical_count)
                            elif float(first_data_df.loc[i, terminal_chemical_list[index]]) > upper_limit:
                                too_high_list.append(index+column_before_chemical_count)
                            elif float(first_data_df.loc[i, terminal_chemical_list[index]]) < lower_limit:
                                too_low_list.append(index+column_before_chemical_count)
                            elif float(first_data_df.loc[i, terminal_chemical_list[index]]) <= upper_limit and float(first_data_df.loc[i, terminal_chemical_list[index]]) >= lower_limit:
                                if upper_limit == -1 and lower_limit != -1:
                                    pass
                                else:
                                    pass
                            if too_low_list:
                                top_table.setRowColors(rows=i, clr='yellow', cols=too_low_list)
                            if too_high_list:
                                top_table.setRowColors(rows=i, clr='red', cols=too_high_list)
            top_table.redraw()
            
            loading_alert.grid() #show loading indicator
            root.update() #update first table UI
            combined_data_df = pd.concat([first_data_df, previous_df.iloc[:-1]], ignore_index=True)

            #load data into bottom table
            bottom_table.model.df = combined_data_df
            previous_df = combined_data_df
            bottom_table.resetColors()
            for i in range(len(combined_data_df)):
                #color sample id
                if combined_data_df.loc[i, "Sample ID"].startswith("ARC FUR"):
                    bottom_table.setRowColors(rows=i, clr='pink', cols=[1])
                if combined_data_df.loc[i, "Sample ID"].startswith("LAD FUR") or combined_data_df.loc[i, "Sample ID"].startswith("LAD TOP"):
                    bottom_table.setRowColors(rows=i, clr='lime', cols=[1])
                if combined_data_df.loc[i, "Sample ID"].startswith("BILLET"):
                    bottom_table.setRowColors(rows=i, clr='royalblue', cols=[1])
                if combined_data_df.loc[i, "Sample ID"].startswith("TUNDISH"):
                    bottom_table.setRowColors(rows=i, clr='orange', cols=[1])
                #color exceed range 
                if quality_list.get(combined_data_df.loc[i, "Quality"]):
                    compare_dict = quality_list[combined_data_df.loc[i, "Quality"]]
                    if compare_dict:
                        for index in range(len(terminal_chemical_list)):
                            too_high_list = []
                            too_low_list = []
                            upper_limit = -1
                            lower_limit = -1
                            if compare_dict.get(terminal_chemical_list[index]):
                                if compare_dict[terminal_chemical_list[index]][0]:
                                    lower_limit = float(compare_dict[terminal_chemical_list[index]][0])
                                if compare_dict[terminal_chemical_list[index]][1]:
                                    upper_limit = float(compare_dict[terminal_chemical_list[index]][1])
                            elif compare_dict.get("Cu10Sn") and terminal_chemical_list[index] == "Cu+10Sn":
                                if compare_dict["Cu10Sn"][0]:
                                    lower_limit = float(compare_dict["Cu10Sn"][0])
                                if compare_dict["Cu10Sn"][1]:
                                    upper_limit = float(compare_dict["Cu10Sn"][1])
                            elif compare_dict.get("CuNiCr") and terminal_chemical_list[index] == "Cu+Cr+Ni":
                                if compare_dict["CuNiCr"][0]:
                                    lower_limit = float(compare_dict["CuNiCr"][0])
                                if compare_dict["CuNiCr"][1]:
                                    upper_limit = float(compare_dict["CuNiCr"][1])
                            if (len(combined_data_df.loc[i, terminal_chemical_list[index]])) == 0:
                                pass
                            elif upper_limit == -1 and lower_limit == -1:
                                pass
                            elif upper_limit == -1 and lower_limit != -1:
                                if float(combined_data_df.loc[i, terminal_chemical_list[index]]) > lower_limit:
                                    pass
                                else:
                                    too_low_list.append(index+column_before_chemical_count)
                            elif float(combined_data_df.loc[i, terminal_chemical_list[index]]) > upper_limit:
                                too_high_list.append(index+column_before_chemical_count)
                            elif float(combined_data_df.loc[i, terminal_chemical_list[index]]) < lower_limit:
                                too_low_list.append(index+column_before_chemical_count)
                            elif float(combined_data_df.loc[i, terminal_chemical_list[index]]) <= upper_limit and float(combined_data_df.loc[i, terminal_chemical_list[index]]) >= lower_limit:
                                if upper_limit == -1 and lower_limit != -1:
                                    pass
                                else:
                                    pass
                            if too_low_list:
                                bottom_table.setRowColors(rows=i, clr='yellow', cols=too_low_list)
                            if too_high_list:
                                bottom_table.setRowColors(rows=i, clr='red', cols=too_high_list)
            bottom_table.redraw()
            update_highlighted_row()
            combined_data_df.iloc[0:0]
            loading_alert.grid_remove()
            root.after(1000, insert_data) # after inserting data, check for new data
        else:
            root.after(5000, insert_data) # if no new data try check again in 5 seconds
    except Exception as e:
        if pc_name == "Main Terminal QA Lab":
            now = datetime.now()
            filename = "log.txt"
            with open(filename, 'a+') as f:
                f.write(f"[{now.strftime('%d/%m/%Y, %H:%M:%S')}] {e}\r")                
        loading_alert.grid_remove()
        if (str(e).find("SELECT") > 0):
            db_connected = False
            reconnect_sql()            
        

def reconnect_sql():
    global db_connected
    global pc_name
    global conn
    global cursor

    if db_connected == False:
        reconnect_alert.grid()
        try:
            if pc_name != "beaglebone":
                conn = pymssql.connect(server='DESKTOP-CB49LML\SQLEXPRESS', user='ssbuser', password='ssb@user', database='SSteelCAD')
            else:
                conn = pymssql.connect(server=r'169.254.92.221', user='ssbuser', password='ssb@user', database='SSteelCAD')
        except:
            print("Not Connected, Retry.")
            root.after(2000, reconnect_sql)
            return
        else:
            db_connected = True
            root.after(2000, insert_data) # after inserting data, rerun insert_data
            cursor = conn.cursor(as_dict=True)
            reconnect_alert.grid_remove()
#search history window
def open_query_window():
    global terminal_chemical_list
    global initial_insert_df
    query_window = tk.Toplevel(root)
    query_window.title("Search History")
    query_db_connected = False
    history_df = []
    if pc_name == "Main Terminal QA Lab":
        query_window.state('zoomed')
    else:
        query_window.attributes("-zoomed",True)

    while query_db_connected == False:
        try:
            if pc_name == "Main Terminal QA Lab":
                query_conn = pymssql.connect(server='DESKTOP-CB49LML\SQLEXPRESS', user='ssbuser', password='ssb@user', database='SSteelCAD')
            else:
                query_conn = pymssql.connect(server=r'169.254.92.221', user='ssbuser', password='ssb@user', database='SSteelCAD')
        except:
            print("Not Connected, Retry.")
        else:
            query_db_connected = True
    query_cursor = query_conn.cursor(as_dict=True)

    def submitsearch():
        nonlocal chemical_result
        nonlocal history_df
        nonlocal history_table

        def open_warning_no_min_window():
            def close_window():
                warning_no_min_window.destroy()
            warning_no_min_window = tk.Toplevel(root)
            warning_no_min_window.grab_set()
            warning_no_min_window.title("Warning")
            warning_no_min_window.focus_set()

            tk.Label(warning_no_min_window,  text ="Please enter Min HeatNo", font=("Segoe UI", 16)).grid(column = 0,  row = 0)
            close_window_button = tk.Button(warning_no_min_window, text="Ok", command = close_window, font=("Segoe UI",14), relief="raised", cursor="hand2")
            close_window_button.grid(column = 0,  row = 1)
        
        def open_warning_no_max_window():
            def close_window():
                warning_no_max_window.destroy()
            warning_no_max_window = tk.Toplevel(root)
            warning_no_max_window.grab_set()
            warning_no_max_window.title("Warning")
            warning_no_max_window.focus_set()

            tk.Label(warning_no_max_window,  text ="Please enter Max HeatNo", font=("Segoe UI", 16)).grid(column = 0,  row = 0)
            close_window_button = tk.Button(warning_no_max_window, text="Ok", command = close_window, font=("Segoe UI",14), relief="raised", cursor="hand2")
            close_window_button.grid(column = 0,  row = 1)
        #form conditions_string
        conditions_string = ""

        if min_heatno_search.get() == "" and max_heatno_search.get() != "":
            root.after(1, open_warning_no_min_window)
            return
        if min_heatno_search.get() != "" and max_heatno_search.get() == "":
            root.after(1, open_warning_no_max_window)
            return
        if min_heatno_search.get() != "" and max_heatno_search.get() != "":
            conditions_string += f"WHERE HeatNo >= '{min_heatno_search.get()}' AND HeatNo <= '{max_heatno_search.get()}' "
        if not (sampleid_search.get() == "" or sampleid_search.get() == "Any"):
            if conditions_string != "":
                conditions_string += "AND SAMPLE_ID = '" + sampleid_search.get() + "' "
            else:
                conditions_string = "WHERE SAMPLE_ID = '" + sampleid_search.get() + "' "
        if not (quality_search.get() == "" or quality_search.get() == "Any"):
            if conditions_string != "":
                conditions_string += "AND Quality = '" + quality_search.get() + "' "
            else:
                conditions_string = "WHERE Quality = '" + quality_search.get() + "' "
        if not (machine_search.get() == "" or machine_search.get() == "Any"):
            if conditions_string != "":
                conditions_string += "AND Machine = '" + machine_search.get() + "' "
            else:
                conditions_string = "WHERE Machine = '" + machine_search.get() + "' "
        if not (program_search.get() == "" or program_search.get() == "Any"):
            if conditions_string != "":
                conditions_string += "AND Program = '" + program_search.get() + "' "
            else:
                conditions_string = "WHERE Program = '" + program_search.get() + "' "
        #date conditions
        if conditions_string != "":
            conditions_string += f"AND Sample_Date >= '{start_cal.get_date()}' AND Sample_Date <= '{start_cal.get_date() + timedelta(days=1)}' "
        else:
            conditions_string = f"WHERE Sample_Date >= '{start_cal.get_date()}' AND Sample_Date <= '{start_cal.get_date() + timedelta(days=1)}' "
        #Filter Chemicals
        chemical_filter_count = 0
        chemical_filter_string = ""
        for chemical in chemical_result:
            if chemical_result[chemical]["var"].get():
                if chemical == "Cu+10Sn":
                    chemical_filter_string += f"[Cu10Sn] AS [Cu+10Sn],"
                elif chemical == "Cu+Cr+Ni":
                    chemical_filter_string += f"[CuNiCr] AS [Cu+Cr+Ni],"
                else:
                    chemical_filter_string += f"[{chemical}], "
                chemical_filter_count += 1
        if chemical_filter_count >= 1:
            chemical_filter_string = chemical_filter_string[:-2]
            chemical_filter_string = "Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, Machine, Program, " + chemical_filter_string
        else:
            chemical_filter_string = "Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, Machine, Program "

        query_string = "SELECT " + chemical_filter_string + " FROM SS_Materials " + conditions_string + "ORDER BY Sample_Date DESC"
        print(query_string)

        history_df = pd.read_sql(query_string, conn)

        def open_warning_zero_window():
            def close_window():
                warning_zero_window.destroy()
            warning_zero_window = tk.Toplevel(root)
            warning_zero_window.grab_set()
            warning_zero_window.title("Warning")
            warning_zero_window.focus_set()

            tk.Label(warning_zero_window,  text ="No data returned.", font=("Segoe UI", 16)).grid(column = 0,  row = 0)
            close_window_button = tk.Button(warning_zero_window, text="Ok", command = close_window, font=("Segoe UI",14), relief="raised", cursor="hand2")
            close_window_button.grid(column = 0,  row = 1)
        
        if len(history_df.index) == 0:
            root.after(1, open_warning_zero_window)
            return
        history_table.model.df = history_df
        history_table.resetColors()

        for i in range(len(history_df)):
            #color sample id
            if history_df.loc[i, "Sample ID"].startswith("ARC FUR"):
                history_table.setRowColors(rows=i, clr='pink', cols=[1])
            if history_df.loc[i, "Sample ID"].startswith("LAD FUR") or history_df.loc[i, "Sample ID"].startswith("LAD TOP"):
                history_table.setRowColors(rows=i, clr='lime', cols=[1])
            if history_df.loc[i, "Sample ID"].startswith("BILLET"):
                history_table.setRowColors(rows=i, clr='royalblue', cols=[1])
            if history_df.loc[i, "Sample ID"].startswith("TUNDISH"):
                history_table.setRowColors(rows=i, clr='orange', cols=[1])
            #color exceed range 
            if quality_list.get(history_df.loc[i, "Quality"]):
                compare_dict = quality_list[history_df.loc[i, "Quality"]]
                if compare_dict:
                    for index in range(len(terminal_chemical_list)):
                        too_high_list = []
                        too_low_list = []
                        upper_limit = -1
                        lower_limit = -1
                        if compare_dict.get(terminal_chemical_list[index]):
                            if compare_dict[terminal_chemical_list[index]][0]:
                                lower_limit = float(compare_dict[terminal_chemical_list[index]][0])
                            if compare_dict[terminal_chemical_list[index]][1]:
                                upper_limit = float(compare_dict[terminal_chemical_list[index]][1])
                        elif compare_dict.get("Cu10Sn") and terminal_chemical_list[index] == "Cu+10Sn":
                            if compare_dict["Cu10Sn"][0]:
                                lower_limit = float(compare_dict["Cu10Sn"][0])
                            if compare_dict["Cu10Sn"][1]:
                                upper_limit = float(compare_dict["Cu10Sn"][1])
                        elif compare_dict.get("CuNiCr") and terminal_chemical_list[index] == "Cu+Cr+Ni":
                            if compare_dict["CuNiCr"][0]:
                                lower_limit = float(compare_dict["CuNiCr"][0])
                            if compare_dict["CuNiCr"][1]:
                                upper_limit = float(compare_dict["CuNiCr"][1])
                        if upper_limit == -1 and lower_limit == -1:
                            pass
                        elif upper_limit == -1 and lower_limit != -1:
                            if float(history_df.loc[i, terminal_chemical_list[index]]) > lower_limit:
                                pass
                            else:
                                too_low_list.append(index+6)
                        elif float(history_df.loc[i, terminal_chemical_list[index]]) > upper_limit:
                            too_high_list.append(index+6)
                        elif float(history_df.loc[i, terminal_chemical_list[index]]) < lower_limit:
                            too_low_list.append(index+6)
                        elif float(history_df.loc[i, terminal_chemical_list[index]]) <= upper_limit and float(history_df.loc[i, terminal_chemical_list[index]]) >= lower_limit:
                            if upper_limit == -1 and lower_limit != -1:
                                pass
                            else:
                                pass
                        if too_low_list:
                            history_table.setRowColors(rows=i, clr='yellow', cols=too_low_list)
                        if too_high_list:
                            history_table.setRowColors(rows=i, clr='red', cols=too_high_list)
        history_table.redraw()
        history_df.iloc[0:0]

    # frame for info
    filter_frame = tk.Frame(query_window)
    filter_frame.pack(side="left",anchor="n", pady=10, padx=5)
    filter_entry_frame = tk.Frame(filter_frame)
    filter_entry_frame.grid(column = 0,  row = 0)
    tk.Label(filter_entry_frame,  text ="Min. Heat No.", font=("Segoe UI", 12)).grid(column = 0,  row = 0, sticky="w")
    min_heatno_search = tk.StringVar() 
    min_heatno_search_entry = tk.Entry(filter_entry_frame, textvariable = min_heatno_search, font=("Segoe UI", 12), width=14) 
    min_heatno_search_entry.grid(column = 1,  row = 0, sticky="e", pady=(0,5))
    tk.Label(filter_entry_frame,  text ="Max. Heat No.", font=("Segoe UI", 12)).grid(column = 0,  row = 1, sticky="w")
    max_heatno_search = tk.StringVar() 
    max_heatno_search_entry = tk.Entry(filter_entry_frame, textvariable = max_heatno_search, font=("Segoe UI", 12), width=14) 
    max_heatno_search_entry.grid(column = 1,  row = 1, sticky="e", pady=(0,5))
    query_cursor.execute("SELECT DISTINCT SAMPLE_ID FROM SS_Materials ORDER BY SAMPLE_ID")
    sampleid_result = ["Any",]
    for item in query_cursor:
        sampleid_result.append(item["SAMPLE_ID"])
    tk.Label(filter_entry_frame,  text ="Sample ID", font=("Segoe UI", 12)).grid(column = 0,  row = 2, sticky="w",pady=(0,5), padx=(0,5))
    sampleid_search = tk.StringVar()
    sampleid_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 12, textvariable = sampleid_search, state="readonly")
    sampleid_chosen["values"] = tuple(sampleid_result)
    sampleid_chosen.current(0)
    sampleid_chosen.grid(column = 1,  row = 2, sticky="e",pady=(0,5))
    tk.Label(filter_entry_frame,  text ="Quality", font=("Segoe UI", 12)).grid(column = 0,  row = 3, sticky="w",pady=(0,5), padx=(0,5))
    query_cursor.execute("SELECT DISTINCT Quality FROM SS_Materials ORDER BY Quality")
    quality_result = ["Any",]
    for item in query_cursor:
        quality_result.append(item["Quality"])
    quality_search = tk.StringVar()
    quality_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 12, textvariable = quality_search, state="readonly")
    quality_chosen["values"] = tuple(quality_result)
    quality_chosen.current(0)
    quality_chosen.grid(column = 1,  row = 3, sticky="e",pady=(0,5))
    tk.Label(filter_entry_frame,  text ="Machine", font=("Segoe UI", 12)).grid(column = 0,  row = 4, sticky="w",pady=(0,5), padx=(0,5))
    query_cursor.execute("SELECT DISTINCT Machine FROM SS_Materials ORDER BY Machine")
    machine_result = ["Any",]
    for item in query_cursor:
        machine_result.append(item["Machine"])
    machine_search = tk.StringVar()
    machine_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 12, textvariable = machine_search, state="readonly")
    machine_chosen["values"] = tuple(machine_result)
    machine_chosen.current(0)
    machine_chosen.grid(column = 1,  row = 4, sticky="e",pady=(0,5))
    tk.Label(filter_entry_frame,  text ="Program", font=("Segoe UI", 12)).grid(column = 0,  row = 5, sticky="w",pady=(0,5), padx=(0,5))
    query_cursor.execute("SELECT DISTINCT Program FROM SS_Materials ORDER BY Program")
    program_result = ["Any",]
    for item in query_cursor:
        program_result.append(item["Program"])
    program_search = tk.StringVar()
    program_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 12, textvariable = program_search, state="readonly")
    program_chosen["values"] = tuple(program_result)
    program_chosen.grid(column = 1,  row = 5, sticky="e",pady=(0,5))
    program_chosen.current(0)
    date_frame = tk.Frame(filter_frame)
    date_frame.grid(column = 0,  row = 2,pady=(0,5), columnspan=2)
    tk.Label(date_frame, text='Date', font=("Segoe UI", 12)).grid(column=0,row=0)
    date_result = []
    query_cursor = conn.cursor()
    query_cursor.execute("SELECT 'CURRENT_TIMESTAMP', CURRENT_TIMESTAMP")
    for row in query_cursor:
        date_result.append(row)
    start_cal = DateEntry(date_frame, justify= "center", font=("Segoe UI", 12), width=13, background='darkroyalblue', foreground='white', date_pattern = 'dd-mm-y', maxdate= date_result[0][1].date(), showothermonthdays = False, showweeknumbers = False, weekendbackground = '#DCDCDC')
    start_cal.grid(column=0,row=1)
    tk.Button(filter_frame, text="Search", command=submitsearch, width = 8,  font=("Segoe UI", 12)).grid(column = 0,  row = 3,pady=5)
    query_cursor = conn.cursor(as_dict=True)
    query_cursor.execute("SELECT Element FROM SS_ElementList ORDER BY Element ASC")
    chemical_result = {}
    tk.Label(filter_frame, text='Show Chemicals', font=("Segoe UI", 12)).grid(column = 0,  row = 4, sticky="w",pady=(5,0))
    chemical_filter_frame = tk.Frame(filter_frame)
    chemical_filter_frame.grid(column = 0,  row = 5,pady=(0,5), columnspan=2)
    chemical_filter_column = 0
    chemical_filter_row = 0

    for chemical in terminal_chemical_list:
        chemical_result[chemical] = {"var": tk.IntVar(value=1)}
        chemical_result[chemical].update({"widget": tk.Checkbutton(chemical_filter_frame, text = chemical, variable = chemical_result[chemical]["var"])})
        chemical_result[chemical]["widget"].grid(column=chemical_filter_column, row=chemical_filter_row, sticky="w")

        if chemical_filter_row >=9:
            chemical_filter_row = 0
            chemical_filter_column += 1
        else:
            chemical_filter_row += 1

    for item in query_cursor:
        if not item['Element'] in terminal_chemical_list:
            chemical_result[item["Element"]] = {"var": tk.IntVar(value=0)}
            chemical_result[item["Element"]].update({"widget": tk.Checkbutton(chemical_filter_frame, text = item["Element"], variable = chemical_result[item["Element"]]["var"])})
            chemical_result[item["Element"]]["widget"].grid(column=chemical_filter_column, row=chemical_filter_row, sticky="w")

            if chemical_filter_row >=9:
                chemical_filter_row = 0
                chemical_filter_column += 1
            else:
                chemical_filter_row += 1

    def export_excel():
        excel_db_connected = False
        while excel_db_connected == False:
            try:
                if pc_name == "Main Terminal QA Lab":
                    excel_conn = pymssql.connect(server='DESKTOP-CB49LML\SQLEXPRESS', user='ssbuser', password='ssb@user', database='SSteelCAD')
                else:
                    excel_conn = pymssql.connect(server=r'169.254.92.221', user='ssbuser', password='ssb@user', database='SSteelCAD')
            except:
                print("Not Connected, Retry.")
            else:
                excel_db_connected = True
        excel_cursor = excel_conn.cursor(as_dict=True)
        nonlocal history_df
        date_result = []
        excel_cursor = excel_conn.cursor()
        excel_cursor.execute("SELECT 'CURRENT_TIMESTAMP', CURRENT_TIMESTAMP")
        for row in excel_cursor:
            date_result.append(row)

        # determining the name of the file
        file_name = f'Data Export {date_result[0][1].strftime("%m-%d-%Y %H%M%S")}.xlsx'
        
        # saving the excel
        history_df.to_excel(file_name, index=False)
        print('DataFrame is written to Excel File successfully.')
        excel_cursor.close()
        excel_conn.close()
        excel_db_connected = False


    if pc_name == "Main Terminal QA Lab":
        tk.Button(filter_frame, text="Export Excel", command=export_excel, font=("Segoe UI", 12)).grid(column = 0,  row = 6,pady=5)

    #Search History Table
    history_table_frame = tk.Frame(query_window)
    history_table_frame.pack(fill='both', expand=True, side="left")
    history_table = Table(history_table_frame, dataframe=top_header_df, maxcellwidth = 60, cellwidth = 60)
    history_table.show()
    history_table.fontsize = "11"
    history_table.setFont()
    if pc_name == "Main Terminal QA Lab":
        history_table.columnwidths['Sample Date'] = 145
        history_table.columnwidths['Sample ID'] = 90
        history_table.columnwidths['HeatNo'] = 60
        history_table.columnwidths['Quality'] = 60
        if display_tables_header.get("Machine"):
            history_table.columnwidths['Machine'] = 35
        if display_tables_header.get("Program"):
            history_table.columnwidths['Program'] = 40
    else:
        history_table.columnwidths['Sample Date'] = 150
        history_table.columnwidths['Sample ID'] = 95
        history_table.columnwidths['HeatNo'] = 65
        history_table.columnwidths['Quality'] = 60
        if display_tables_header.get("Machine"):
            history_table.columnwidths['Machine'] = 35
        if display_tables_header.get("Program"):
            history_table.columnwidths['Program'] = 40
    
    root.option_add('*TCombobox*Listbox.font', ("Segoe UI", 12))
    history_table.rowselectedcolor = "aqua"


def lock_unlock_column():
    global lock_status
    def do_nothing(e):
        return
    if lock_status == False:
        top_table.colheader.bind('<Button-1>',do_nothing)
        top_table.colheader.bind('<ButtonRelease-1>',do_nothing)
        top_table.colheader.bind('<B1-Motion>',do_nothing)
        top_table.colheader.bind('<Motion>',do_nothing)
        top_table.colheader.bind('<Button-3>',do_nothing)

        bottom_table.colheader.bind('<Button-1>',do_nothing)
        bottom_table.colheader.bind('<ButtonRelease-1>',do_nothing)
        bottom_table.colheader.bind('<Motion>',do_nothing)
        bottom_table.colheader.bind('<B1-Motion>',do_nothing)
        bottom_table.colheader.bind('<Button-3>',do_nothing)

        lock_text.set("Unlock")        
        lock_status = True
    else:
        top_table.colheader.bind('<Button-1>',top_table.colheader.handle_left_click)
        top_table.colheader.bind('<ButtonRelease-1>',top_table.colheader.handle_left_release)
        top_table.colheader.bind('<Shift-Button-1>',top_table.colheader.handle_left_shift_click)
        top_table.colheader.bind('<B1-Motion>',top_table.colheader.handle_mouse_drag)
        top_table.colheader.bind('<Motion>',top_table.colheader.handle_mouse_move)
        top_table.colheader.bind('<Button-3>',top_table.colheader.handle_right_click)

        bottom_table.colheader.bind('<Button-1>',bottom_table.colheader.handle_left_click)
        bottom_table.colheader.bind('<ButtonRelease-1>',bottom_table.colheader.handle_left_release)
        bottom_table.colheader.bind('<Shift-Button-1>',bottom_table.colheader.handle_left_shift_click)
        bottom_table.colheader.bind('<B1-Motion>',bottom_table.colheader.handle_mouse_drag)
        bottom_table.colheader.bind('<Motion>',bottom_table.colheader.handle_mouse_move)
        bottom_table.colheader.bind('<Button-3>',bottom_table.colheader.handle_right_click)
        
        lock_text.set("Lock")
        lock_status = False

ser = None
def export_data():
    global ser
    export_db_connected = False
    if not ser:
        ser = serial.Serial(port="COM6", baudrate=9600, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, bytesize=serial.EIGHTBITS, timeout = 0) 
    
    while export_db_connected == False:
        try:
            if pc_name == "Main Terminal QA Lab":
                export_conn = pymssql.connect(server='DESKTOP-CB49LML\SQLEXPRESS', user='ssbuser', password='ssb@user', database='SSteelCAD')
            else:
                export_conn = pymssql.connect(server=r'169.254.92.221', user='ssbuser', password='ssb@user', database='SSteelCAD')
        except:
            print("Not Connected, Retry.")
        else:
            export_db_connected = True
    export_cursor = export_conn.cursor(as_dict=True)

    selected_row_datetime = bottom_table.getSelectedRowData().iloc[0]['Sample Date']
    export_cursor.execute(f"SELECT * FROM SS_Materials WHERE Sample_Date = '{selected_row_datetime}'")
    export_data = []
    for row in export_cursor:
        export_data.append(row)
    ser.write(f"{export_data[0]['HeatNo']};{export_data[0]['Sample_ID']};-;{export_data[0]['C']};{export_data[0]['Si']};{export_data[0]['Mn']};{export_data[0]['P']};{export_data[0]['S']};{export_data[0]['Cr']};{export_data[0]['Ni']};{export_data[0]['Mo']};{export_data[0]['V']};{export_data[0]['W']};{export_data[0]['Cu']};{export_data[0]['Al']};{export_data[0]['Nb']};{export_data[0]['Ti']};{export_data[0]['Sn']};{export_data[0]['B']};{export_data[0]['As']};{export_data[0]['Pb']};{export_data[0]['Ca']};{export_data[0]['Fe']};0;{export_data[0]['Co']};{export_data[0]['Zr']};{export_data[0]['Zn']};{export_data[0]['Ce']};{export_data[0]['Mn/S']};{export_data[0]['Mn/Si']};{export_data[0]['Cu10Sn']};{export_data[0]['CuNiCr']};".encode())

# setup connection to db
while db_connected == False:
    try:
        if pc_name != "beaglebone":
            conn = pymssql.connect(server='DESKTOP-CB49LML\SQLEXPRESS', user='ssbuser', password='ssb@user', database='SSteelCAD')
        else:
            conn = pymssql.connect(server=r'169.254.92.221', user='ssbuser', password='ssb@user', database='SSteelCAD')
    except:
        print("Not Connected, Retry.")
    else:
        db_connected = True
cursor = conn.cursor(as_dict=True)
if pc_name == "beaglebone":
    pc_name = get_mac_address()
cursor.execute(f"SELECT Device FROM SS_Device WHERE Address = '{pc_name}'")
for row in cursor:
    terminal.append(row)
cursor.execute(f"SELECT Element, Count, Device FROM SS_Screen WHERE Device = '{terminal[0]['Device']}' ORDER BY Count")
pc_name = terminal[0]['Device']

for row in cursor:
    chemical_show_and_order.append(row)

cursor.execute("SELECT DISTINCT Quality FROM SS_Materials")
distinct_quality_list = []
for distinct_quality in cursor:
    distinct_quality_list.append(distinct_quality)
quality_list = {}
for quality in distinct_quality_list:
    cursor.execute(f"SELECT Grade, Element, RangeA, RangeB FROM SS_ElementRange WHERE Grade = '{quality['Quality']}'")
    for item in cursor:
        if quality_list.get(item["Grade"]):
            quality_list[item["Grade"]].update({item["Element"]:(item["RangeA"], item["RangeB"])})
        else:
            quality_list[item["Grade"]] = {item["Element"]:(item["RangeA"], item["RangeB"])}

terminal_chemical_list = []
terminal_chemical_list_string = ""
for chemical in chemical_show_and_order:
    if chemical['Element'] == "Cu10Sn":
        terminal_chemical_list_string += f"[Cu10Sn] AS [Cu+10Sn],"
        terminal_chemical_list.append("Cu+10Sn")
    elif chemical['Element'] == "CuNiCr":
        terminal_chemical_list_string += f"[CuNiCr] AS [Cu+Cr+Ni],"
        terminal_chemical_list.append("Cu+Cr+Ni")
    else:
        terminal_chemical_list_string += f"[{chemical['Element']}],"
        terminal_chemical_list.append(chemical['Element'])

terminal_chemical_list_string = terminal_chemical_list_string[:-1]

display_tables_header = {}
first_insert_query = ""
if pc_name == "Main Terminal QA Lab":
    first_insert_query = f"SELECT TOP 400 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, Machine, Program, {terminal_chemical_list_string} FROM SS_Materials ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    display_tables_header["Machine"] = [""]
    display_tables_header["Program"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]
elif pc_name == "Scrap Cabin":
    first_insert_query = f"SELECT TOP 150 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]
elif pc_name == "Arc Furnace":
    first_insert_query = f"SELECT TOP 150 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]
elif pc_name == "Ladle Furnace":
    first_insert_query = f"SELECT TOP 150 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' OR Sample_ID LIKE 'CCM%' OR Sample_ID LIKE 'BILLET%' OR Sample_ID LIKE 'TUNDISH%' ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]
elif pc_name == "CCM":
    first_insert_query = f"SELECT TOP 150 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' OR Sample_ID LIKE 'CCM%' OR Sample_ID LIKE 'BILLET%' OR Sample_ID LIKE 'TUNDISH%' ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]
elif pc_name == "Test Device":
    first_insert_query = f"SELECT TOP 150 Sample_Date AS [Sample Date], Sample_ID AS [Sample ID], HeatNo, Quality, {terminal_chemical_list_string} FROM SS_Materials WHERE Sample_ID LIKE 'ARC FUR%' OR Sample_ID LIKE 'LAD TOP%' OR Sample_ID LIKE 'LAD FUR%' ORDER BY Sample_Date DESC"
    display_tables_header["Sample Date"] = [""]
    display_tables_header["Sample ID"] = [""]
    display_tables_header["HeatNo"] = [""]
    display_tables_header["Quality"] = [""]
    for c in terminal_chemical_list:
        display_tables_header[c] = [""]

top_header_df = pd.DataFrame(display_tables_header)
previous_new_df = pd.DataFrame(display_tables_header)
initial_insert_df = pd.read_sql(first_insert_query, conn)

root = tk.Tk()
root.title("Chemical Analysis Display")
if pc_name == "Main Terminal QA Lab":
    root.state('zoomed')
    column_before_chemical_count = 6
else:
    root.attributes("-zoomed",True)
    column_before_chemical_count = 4
header_frame = tk.Frame(root)
header_frame.config(bg="#00AAE4")
title = tk.Label(header_frame, text="Chemical Analysis Display", font=("Segoe UI",20,"bold"), bg="#00AAE4", fg ="white")
title.pack(side="left")
filler_frame = tk.Frame(header_frame)
filler_frame.pack(side="left",expand=True)
filler_frame.config(bg="#00AAE4")
loading_alert = tk.Label(filler_frame, text="Updating Main Table...", font=("Segoe UI",12,"bold"), bg="#00AAE4", fg ="white")
loading_alert.grid(column=0,row=0)
loading_alert.grid_remove()
reconnect_alert = tk.Label(filler_frame, text="Connection To QA Lab Lost", font=("Segoe UI",12,"bold"), bg="#00AAE4", fg ="white")
reconnect_alert.grid(column=0,row=0)
reconnect_alert.grid_remove()
if pc_name == "Main Terminal QA Lab":
    export_button = tk.Button(header_frame, text="Export", command = export_data, font=("Segoe UI",13), relief="raised", cursor="hand2")
    export_button.pack(side="left", fill="y", padx=10)
query_button = tk.Button(header_frame, text="Search History", command = open_query_window, font=("Segoe UI",13), relief="raised", cursor="hand2")
query_button.pack(side="left", fill="y")
lock_text = tk.StringVar()
if lock_status:
    lock_text.set("Unlock")
else:
    lock_text.set("Lock")
lock_button = tk.Button(header_frame, textvariable=lock_text, command = lock_unlock_column, font=("Segoe UI",13), relief="raised", cursor="hand2")
lock_button.pack(side="left", fill="y", padx=10)
header_frame.pack(fill="x")

content_frame=tk.Frame(root)
content_frame.pack(fill="both",expand=True)
content_frame.config(bg="white")

top_table_frame = tk.Frame(content_frame)
top_table_frame.pack(fill='both', expand=False)
top_table = Table(top_table_frame, dataframe=top_header_df, maxcellwidth = 60, cellwidth = 60,  height=32, editable=False)
top_table.show()
top_table.fontsize = "11"
top_table.setFont()
if pc_name == "Main Terminal QA Lab":
    top_table.columnwidths['Sample Date'] = 145
    top_table.columnwidths['Sample ID'] = 90
    top_table.columnwidths['HeatNo'] = 60
    top_table.columnwidths['Quality'] = 60
    if display_tables_header.get("Machine"):
        top_table.columnwidths['Machine'] = 35
    if display_tables_header.get("Program"):
        top_table.columnwidths['Program'] = 40
else:
    top_table.columnwidths['Sample Date'] = 150
    top_table.columnwidths['Sample ID'] = 95
    top_table.columnwidths['HeatNo'] = 65
    top_table.columnwidths['Quality'] = 60
    if display_tables_header.get("Machine"):
        top_table.columnwidths['Machine'] = 35
    if display_tables_header.get("Program"):
        top_table.columnwidths['Program'] = 40

bottom_table_frame = tk.Frame(content_frame)
bottom_table_frame.pack(fill='both', expand=True)
bottom_table = Table(bottom_table_frame, dataframe=initial_insert_df, maxcellwidth = 60, cellwidth = 60, editable=False)
bottom_table.show()
bottom_table.fontsize = "11"
bottom_table.setFont()
if pc_name == "Main Terminal QA Lab":
    bottom_table.columnwidths['Sample Date'] = 145
    bottom_table.columnwidths['Sample ID'] = 90
    bottom_table.columnwidths['HeatNo'] = 60
    bottom_table.columnwidths['Quality'] = 60
    if display_tables_header.get("Machine"):
        bottom_table.columnwidths['Machine'] = 35
    if display_tables_header.get("Program"):
        bottom_table.columnwidths['Program'] = 40
else:
    bottom_table.columnwidths['Sample Date'] = 150
    bottom_table.columnwidths['Sample ID'] = 95
    bottom_table.columnwidths['HeatNo'] = 65
    bottom_table.columnwidths['Quality'] = 60
    if display_tables_header.get("Machine"):
        bottom_table.columnwidths['Machine'] = 35
    if display_tables_header.get("Program"):
        bottom_table.columnwidths['Program'] = 40
def update_highlighted_row():
    global previously_clicked_row
    previously_clicked_row +=1
    """Handle left click"""
    bottom_table.rowheader.startrow = previously_clicked_row
    if 0 <= previously_clicked_row < bottom_table.rowheader.table.rows:
        bottom_table.rowheader.delete('rect')
        bottom_table.rowheader.table.delete('entry')
        bottom_table.rowheader.table.delete('multicellrect')
        bottom_table.rowheader.table.multiplerowlist = []
        bottom_table.rowheader.table.multiplerowlist.append(previously_clicked_row)
        bottom_table.rowheader.drawSelectedRows(previously_clicked_row)
        bottom_table.rowheader.table.drawMultipleRows(bottom_table.rowheader.table.multiplerowlist)

def rowheader_handle_left_click(event):
    global previously_clicked_row
    """Handle left click"""
    rowclicked = bottom_table.rowheader.table.get_row_clicked(event)
    previously_clicked_row = rowclicked
    bottom_table.rowheader.startrow = rowclicked
    if 0 <= rowclicked < bottom_table.rowheader.table.rows:
        bottom_table.rowheader.delete('rect')
        bottom_table.rowheader.table.delete('entry')
        bottom_table.rowheader.table.delete('multicellrect')
        #set row selected
        # bottom_table.rowheader.table.setSelectedRow(rowclicked)
        # bottom_table.rowheader.table.drawSelectedRow()
        # bottom_table.rowheader.drawSelectedRows(bottom_table.rowheader.table.currentrow)
        bottom_table.rowheader.table.multiplerowlist = []
        bottom_table.rowheader.table.multiplerowlist.append(rowclicked)
        bottom_table.rowheader.drawSelectedRows(rowclicked)
        bottom_table.rowheader.table.drawMultipleRows(bottom_table.rowheader.table.multiplerowlist)
    return
bottom_table.rowheader.bind('<Button-1>',rowheader_handle_left_click)
top_table.rowselectedcolor = "aqua"
bottom_table.rowselectedcolor = "aqua"
for i in range(len(initial_insert_df)):
    #record latest record time
    if i == 0:
        latest_record_time = initial_insert_df.loc[i, "Sample Date"]
        print(latest_record_time)
    #color sample id
    if initial_insert_df.loc[i, "Sample ID"].startswith("ARC FUR"):
        bottom_table.setRowColors(rows=i, clr='pink', cols=[1])
    if initial_insert_df.loc[i, "Sample ID"].startswith("LAD FUR") or initial_insert_df.loc[i, "Sample ID"].startswith("LAD TOP"):
        bottom_table.setRowColors(rows=i, clr='lime', cols=[1])
    if initial_insert_df.loc[i, "Sample ID"].startswith("BILLET"):
        bottom_table.setRowColors(rows=i, clr='royalblue', cols=[1])
    if initial_insert_df.loc[i, "Sample ID"].startswith("TUNDISH"):
        bottom_table.setRowColors(rows=i, clr='orange', cols=[1])
    #color exceed range 
    if quality_list.get(initial_insert_df.loc[i, "Quality"]):
        compare_dict = quality_list[initial_insert_df.loc[i, "Quality"]]
        if compare_dict:
            for index in range(len(terminal_chemical_list)):
                too_high_list = []
                too_low_list = []
                upper_limit = -1
                lower_limit = -1
                if compare_dict.get(terminal_chemical_list[index]):
                    if compare_dict[terminal_chemical_list[index]][0]:
                        lower_limit = float(compare_dict[terminal_chemical_list[index]][0])
                    if compare_dict[terminal_chemical_list[index]][1]:
                        upper_limit = float(compare_dict[terminal_chemical_list[index]][1])
                elif compare_dict.get("Cu10Sn") and terminal_chemical_list[index] == "Cu+10Sn":
                    if compare_dict["Cu10Sn"][0]:
                        lower_limit = float(compare_dict["Cu10Sn"][0])
                    if compare_dict["Cu10Sn"][1]:
                        upper_limit = float(compare_dict["Cu10Sn"][1])
                elif compare_dict.get("CuNiCr") and terminal_chemical_list[index] == "Cu+Cr+Ni":
                    if compare_dict["CuNiCr"][0]:
                        lower_limit = float(compare_dict["CuNiCr"][0])
                    if compare_dict["CuNiCr"][1]:
                        upper_limit = float(compare_dict["CuNiCr"][1])
                if (len(initial_insert_df.loc[i, terminal_chemical_list[index]])) == 0:
                    pass
                elif upper_limit == -1 and lower_limit == -1:
                    pass
                elif upper_limit == -1 and lower_limit != -1:
                    if float(initial_insert_df.loc[i, terminal_chemical_list[index]]) > lower_limit:
                        pass
                    else:
                        too_low_list.append(index+column_before_chemical_count)
                elif float(initial_insert_df.loc[i, terminal_chemical_list[index]]) > upper_limit:
                    too_high_list.append(index+column_before_chemical_count)
                elif float(initial_insert_df.loc[i, terminal_chemical_list[index]]) < lower_limit:
                    too_low_list.append(index+column_before_chemical_count)
                elif float(initial_insert_df.loc[i, terminal_chemical_list[index]]) <= upper_limit and float(initial_insert_df.loc[i, terminal_chemical_list[index]]) >= lower_limit:
                    if upper_limit == -1 and lower_limit != -1:
                        pass
                    else:
                        pass
                if too_low_list:
                    bottom_table.setRowColors(rows=i, clr='yellow', cols=too_low_list)
                if too_high_list:
                    bottom_table.setRowColors(rows=i, clr='red', cols=too_high_list)
previous_df = initial_insert_df
def do_nothing(e):
    return

root.after(1, insert_data)
root.mainloop()
