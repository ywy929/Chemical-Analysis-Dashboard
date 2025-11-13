# Chemical Analysis Display

A real-time chemical analysis monitoring system designed for BeagleBone Black and Windows platforms. This application displays material sample data from steel production processes with color-coded quality indicators.

## Overview

This Python-based application provides a real-time display interface for chemical analysis data from steel manufacturing. It connects to a Microsoft SQL Server database to retrieve and display sample information, automatically highlighting values that fall outside specified quality ranges.

## Target Hardware

- **Primary Platform**: BeagleBone Black
- **Secondary Platform**: Windows PC
- **Network**: Industrial Ethernet connection to SQL Server

## Features

- **Real-time Data Display**: Automatically polls database for new chemical analysis results
- **Dual Table View**:
  - Top table: Most recent updates
  - Bottom table: Historical data with scrolling
- **Color-coded Indicators**:
  - **Pink**: Arc Furnace samples (ARC FUR)
  - **Lime**: Ladle Furnace/Top samples (LAD FUR, LAD TOP)
  - **Royal Blue**: Billet samples
  - **Orange**: Tundish samples
  - **Red**: Chemical values above acceptable range
  - **Yellow**: Chemical values below acceptable range
- **Terminal-specific Filtering**: Different displays for different locations:
  - Main Terminal QA Lab
  - Scrap Cabin
  - Arc Furnace
  - Ladle Furnace
  - CCM (Continuous Casting Machine)
- **Search History**: Query historical data with filters for date, heat number, sample ID, quality, machine, and program
- **Excel Export**: Export data to Excel files (Main Terminal only)
- **Serial Export**: Export selected data via COM port for external devices
- **Column Locking**: Lock/unlock table column widths

## System Requirements

### Hardware
- BeagleBone Black (or Windows PC for development/main terminal)
- Network connection to SQL Server
- Serial port (COM6) for data export functionality
- Display screen (fullscreen mode supported)

### Software Dependencies

See [requirements.txt](requirements.txt) for complete list. Key dependencies:
- Python 3.x
- pandas 1.3.5
- tkinter (GUI framework)
- pandastable 0.13.0
- pymssql 2.2.7 (SQL Server connectivity)
- pyserial 3.5 (serial communication)
- tkcalendar 1.6.1
- getmac 0.8.3

## Usage

### Main Interface

1. **Search History Button**: Opens search dialog to query historical data
2. **Lock/Unlock Button**: Lock or unlock column resizing
3. **Export Button** (Main Terminal only): Export selected row data via serial port

### Search History Dialog

Filter data by:
- **Heat Number Range**: Min/Max heat numbers
- **Sample ID**: Specific sample location
- **Quality**: Steel grade
- **Machine**: Analysis machine
- **Program**: Analysis program
- **Date**: Single date selection
- **Chemical Elements**: Select which elements to display

Click **Search** to execute query. Results can be exported to Excel (Main Terminal only).

### Auto-refresh Behavior

- New data check: Every 1 second when data available
- Retry interval: Every 5 seconds when no new data
- Auto-reconnect on database connection loss

## Serial Communication

Format for exported data (COM6, 9600 baud, 8N1):
```
HeatNo;Sample_ID;-;C;Si;Mn;P;S;Cr;Ni;Mo;V;W;Cu;Al;Nb;Ti;Sn;B;As;Pb;Ca;Fe;0;Co;Zr;Zn;Ce;Mn/S;Mn/Si;Cu10Sn;CuNiCr;
```

## Error Logging

The Main Terminal QA Lab logs errors to [log.txt](log.txt) with timestamp format:
```
[DD/MM/YYYY, HH:MM:SS] Error message
```
