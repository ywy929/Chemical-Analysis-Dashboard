
import pandas as pd
import tkinter as tk
from tkinter import ttk
from pandastable import Table, TableModel
from pandas import DataFrame
import pymssql
from getmac import get_mac_address
from threading import Thread
from datetime import timedelta
from tkcalendar import DateEntry
import socket

pc_name = socket.gethostname()
terminal = []
chemical_show_and_order = []
query_db_connected = False
history_df = []

while query_db_connected == False:
    try:
        if pc_name != "beaglebone":
            query_conn = pymssql.connect(server='LAPTOP-JAVQP7FJ\SQLEXPRESS', user='yeow_user', password='yeow@user', database='SSteelCAD')
        else:
            query_conn = pymssql.connect(server=r'192.168.0.141', user='ssbuser', password='ssb@user', database='SSteelCAD')
    except:
        print("Not Connected, Retry.")
    else:
        query_db_connected = True
query_cursor = query_conn.cursor(as_dict=True)
if pc_name == "beaglebone":
    pc_name = get_mac_address()

query_cursor.execute(f"SELECT Device FROM SS_Device WHERE Address = '{pc_name}'")
for row in query_cursor:
    terminal.append(row)

query_cursor.execute(f"SELECT Element, Count, Device FROM SS_Screen WHERE Device = '{terminal[0]['Device']}' ORDER BY Count")
pc_name = terminal[0]['Device']
for row in query_cursor:
    chemical_show_and_order.append(row)

query_cursor.execute("SELECT DISTINCT Quality FROM SS_Materials")
distinct_quality_list = []
for distinct_quality in query_cursor:
    distinct_quality_list.append(distinct_quality)
quality_list = {}
for quality in distinct_quality_list:
    query_cursor.execute(f"SELECT Grade, Element, RangeA, RangeB FROM SS_ElementRange WHERE Grade = '{quality['Quality']}'")
    for item in query_cursor:
        if quality_list.get(item["Grade"]):
            quality_list[item["Grade"]].update({item["Element"]:(item["RangeA"], item["RangeB"])})
        else:
            quality_list[item["Grade"]] = {item["Element"]:(item["RangeA"], item["RangeB"])}

display_tables_header = {}
display_tables_header["Sample Date"] = [""]
display_tables_header["Sample ID"] = [""]
display_tables_header["HeatNo"] = [""]
display_tables_header["Quality"] = [""]
display_tables_header["Machine"] = [""]
display_tables_header["Program"] = [""]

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

for c in terminal_chemical_list:
    display_tables_header[c] = [""]

header_df = pd.DataFrame(display_tables_header)

root = tk.Tk()
root.title("Search History")
root.state('zoomed')
query_db_connected = False

def submitsearch():
    global chemical_result
    global history_df
    global history_table

    #form conditions_string
    conditions_string = ""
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

    history_df = pd.read_sql(query_string, query_conn)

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
            history_table.setRowColors(rows=i, clr='blue', cols=[1])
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
filter_frame = tk.Frame(root)
filter_frame.pack(side="left",anchor="n", pady=10, padx=5)
filter_entry_frame = tk.Frame(filter_frame)
filter_entry_frame.grid(column = 0,  row = 0)
tk.Label(filter_entry_frame,  text ="Min. Heat No.", font=("Segoe UI", 12)).grid(column = 0,  row = 0, sticky="w")
min_heatno_search = tk.StringVar() 
min_heatno_search_entry = tk.Entry(filter_entry_frame, textvariable = min_heatno_search, font=("Segoe UI", 12)) 
min_heatno_search_entry.grid(column = 1,  row = 0, sticky="e", pady=(0,5))
tk.Label(filter_entry_frame,  text ="Max. Heat No.", font=("Segoe UI", 12)).grid(column = 0,  row = 1, sticky="w")
max_heatno_search = tk.StringVar() 
max_heatno_search_entry = tk.Entry(filter_entry_frame, textvariable = max_heatno_search, font=("Segoe UI", 12)) 
max_heatno_search_entry.grid(column = 1,  row = 1, sticky="e", pady=(0,5))
query_cursor.execute("SELECT DISTINCT SAMPLE_ID FROM SS_Materials ORDER BY SAMPLE_ID")
sampleid_result = ["Any",]
for item in query_cursor:
    sampleid_result.append(item["SAMPLE_ID"])
tk.Label(filter_entry_frame,  text ="Sample ID", font=("Segoe UI", 12)).grid(column = 0,  row = 2, sticky="w",pady=(0,5), padx=(0,5))
sampleid_search = tk.StringVar()
sampleid_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 18, textvariable = sampleid_search, state="readonly")
sampleid_chosen["values"] = tuple(sampleid_result)
sampleid_chosen.current(0)
sampleid_chosen.grid(column = 1,  row = 2, sticky="e",pady=(0,5))
tk.Label(filter_entry_frame,  text ="Quality", font=("Segoe UI", 12)).grid(column = 0,  row = 3, sticky="w",pady=(0,5), padx=(0,5))
query_cursor.execute("SELECT DISTINCT Quality FROM SS_Materials ORDER BY Quality")
quality_result = ["Any",]
for item in query_cursor:
    quality_result.append(item["Quality"])
quality_search = tk.StringVar()
quality_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 18, textvariable = quality_search, state="readonly")
quality_chosen["values"] = tuple(quality_result)
quality_chosen.current(0)
quality_chosen.grid(column = 1,  row = 3, sticky="e",pady=(0,5))
tk.Label(filter_entry_frame,  text ="Machine", font=("Segoe UI", 12)).grid(column = 0,  row = 4, sticky="w",pady=(0,5), padx=(0,5))
query_cursor.execute("SELECT DISTINCT Machine FROM SS_Materials ORDER BY Machine")
machine_result = ["Any",]
for item in query_cursor:
    machine_result.append(item["Machine"])
machine_search = tk.StringVar()
machine_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 18, textvariable = machine_search, state="readonly")
machine_chosen["values"] = tuple(machine_result)
machine_chosen.current(0)
machine_chosen.grid(column = 1,  row = 4, sticky="e",pady=(0,5))
tk.Label(filter_entry_frame,  text ="Program", font=("Segoe UI", 12)).grid(column = 0,  row = 5, sticky="w",pady=(0,5), padx=(0,5))
query_cursor.execute("SELECT DISTINCT Program FROM SS_Materials ORDER BY Program")
program_result = ["Any",]
for item in query_cursor:
    program_result.append(item["Program"])
program_search = tk.StringVar()
program_chosen = ttk.Combobox(filter_entry_frame, font = ("Segoe UI", 12), width = 18, textvariable = program_search, state="readonly")
program_chosen["values"] = tuple(program_result)
program_chosen.grid(column = 1,  row = 5, sticky="e",pady=(0,5))
program_chosen.current(0)
date_frame = tk.Frame(filter_frame)
date_frame.grid(column = 0,  row = 2,pady=(0,5), columnspan=2)
tk.Label(date_frame, text='Date', font=("Segoe UI", 12)).grid(column=0,row=0)
date_result = []
query_cursor = query_conn.cursor()
query_cursor.execute("SELECT 'CURRENT_TIMESTAMP', CURRENT_TIMESTAMP")
for row in query_cursor:
    date_result.append(row)
start_cal = DateEntry(date_frame, justify= "center", font=("Segoe UI", 12), width=13, background='darkblue', foreground='white', date_pattern = 'dd-mm-y', maxdate= date_result[0][1].date(), showothermonthdays = False, showweeknumbers = False, weekendbackground = '#DCDCDC')
start_cal.grid(column=0,row=1)
tk.Button(filter_frame, text="Search", command=submitsearch, width = 8,  font=("Segoe UI", 12)).grid(column = 0,  row = 3,pady=5)
query_cursor = query_conn.cursor(as_dict=True)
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
                excel_conn = pymssql.connect(server='LAPTOP-JAVQP7FJ\SQLEXPRESS', user='yeow_user', password='yeow@user', database='SSteelCAD')
            else:
                excel_conn = pymssql.connect(server=r'192.168.0.141', user='ssbuser', password='ssb@user', database='SSteelCAD')
        except:
            print("Not Connected, Retry.")
        else:
            excel_db_connected = True
    excel_cursor = excel_conn.cursor(as_dict=True)
    global history_df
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
history_table_frame = tk.Frame(root)
history_table_frame.pack(fill='both', expand=True, side="left")
history_table = Table(history_table_frame, dataframe=header_df, maxcellwidth = 55, cellwidth = 55)
history_table.show()
history_table.fontsize = "11"
history_table.setFont()
history_table.columnwidths['Sample Date'] = 145
history_table.columnwidths['Sample ID'] = 90
history_table.columnwidths['HeatNo'] = 60
history_table.columnwidths['Quality'] = 60
if display_tables_header.get("Machine"):
    history_table.columnwidths['Machine'] = 35
if display_tables_header.get("Program"):
    history_table.columnwidths['Program'] = 40
root.option_add('*TCombobox*Listbox.font', ("Segoe UI", 12))

root.mainloop()