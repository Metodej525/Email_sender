from dataclasses import dataclass

import pandas as pd
import configparser
import tkinter as tk

from pathlib import Path
from collections.abc import Callable
from tkinter import Button, Label, Frame, Entry, ttk

from core.protocols import AppStateProtocol, ExcelLoaderFactory, SheetManagerFactory


class ExcelTab(Frame):
    def __init__(self, notebook: ttk.Notebook,
                 safe_write_config: Callable[[configparser.ConfigParser,str],None],
                 config: configparser.ConfigParser,
                 ExcelLoader: ExcelLoaderFactory,
                 excel_raw_load: Callable[[str | Path,str],pd.DataFrame],
                 SheetManager: SheetManagerFactory,
                 excel_path_load: Callable[[configparser.ConfigParser,str, str, list[str],
                                            Callable[[configparser.ConfigParser, str], None]],
                                            Callable[[str], None],AppStateProtocol,None],
                 get_excel_path_status,
                 app_state: AppStateProtocol):
        # inicializace rodičovské třídy
        super().__init__(notebook)

        self.sheet_widget_dataclass = SheetWidgetData(sheet_btn_widgets=[],
                                                      sheet_label_widgets=[])
        # funkce pro načítání excelu
        self.ExcelLoader = ExcelLoader

        self.SheetManager = SheetManager

        # dataframe s daty z excelu
        self.app_state = app_state

        # funkce pro bezpečný zápis configu
        self.safe_write_config = safe_write_config

        # konfigurace
        self.config = config

        #
        self.get_excel_path_status = get_excel_path_status
        #
        self.excel_path_load = excel_path_load

        #
        self.excel_raw_load= excel_raw_load

        # Nastavení slovníku s cestami k více Excel souborům
        self.path_dict = self.get_excel_path_status(self.config)

        self.rows = []

        self.initial_rows_load()



    def initial_rows_load(self) -> None:

        for n, (path_key, path_value) in enumerate(self.path_dict.items()):
            row = ExcelRow(self)
            row.grid(row=n + 1, column=0, sticky="ew")

            row.create_row(
                row_grid=0,
                key_path=path_key,
                path_value=path_value
            )
            if len(self.rows) == 1:
                row.load_excel(path_key,path_value,0,0)
class ExcelRow(Frame):
    """
    Reprezentuje jeden řádek widgetů v ExcelTab
    Obsahuje:
    - Entry s filepath daného excelu
    - Button pro načtení excelu (ačte jeho první list)
    - Sheet Label - pro instanci s načteným excelem v appstate df
    - Sheet Buttons - pro instanci s načteným excelem v appstate df
    """
    def __init__(self,parent) -> None:

        super().__init__(parent)

        # --- internal state ---
        self.parent = parent
        self.sheet_list = []
        self.number_of_sheets = 0
        self.sheet_widgets = []


    def create_row(self, row_grid: int,
                   key_path: str,
                   path_value: str
                   ) -> None:
        """
        Vytvoří řádek s widgety Entry, Button pro danou instanci ExcelRow
        Přidá tu samou instaci do parent listu rows
        """

        # Načte sheet list + jejich počet daného excelu
        self.sheet_list, self.number_of_sheets = self.parent.SheetManager(key_path, self.parent.config).sheet_checker()

        path_entry = Entry(self)
        path_entry.grid(column=0, row=row_grid, sticky="w", padx=5, pady=5)
        path_entry.insert(0, f'{path_value}')

        button_excel = Button(self,
                              text='Load Excel',
                              command= lambda: self.load_excel(key_path,
                                                               path_value,
                                                               row_grid,
                                                               self.sheet_list[0]))

        button_excel.grid(column=1, row=row_grid, sticky="nw", padx=5, pady=5)

        # Přidá tu instanci rows do parent listu
        self.parent.rows.append(self)

    def load_excel(self,
                   key_path: str,
                   path_value: str,
                   row_grid: int,
                   sheet=None
                   ) -> None:
        """
        Načte daný list excelu podle argumentu sheet
        smaže předchozí sheet widgety a vytvoří nové
        přepíše aktuální filepath do appstate
         """

        if isinstance(sheet,int):
            sheet = self.sheet_list[sheet]

        self.parent.ExcelLoader(self.parent.config,
                                self.parent.excel_raw_load,
                                self.parent.app_state).excel_load(path_value, sheet= sheet)

        # Podmínka kontruluje jestli není file path stejná jako už načtená v app state, tedy jestli nejde o stejný excel aby se znovu nevytvářeli sheet widgety
        if self.parent.app_state.get_file_path()[1] == path_value:
            if self.parent.sheet_widget_dataclass.sheet_btn_widgets:
                return
            else:
                self._delete_sheet_widgets()
                self._load_sheet_widgets(row_grid, key_path, path_value, self.sheet_list)
                self.parent.app_state.set_file_path(key_path, path_value)
                return

        # Přepíše aktuální filepath do appstate pokud chybí (u prvního spuštění)
        self.parent.app_state.set_file_path(key_path, path_value)

        # Smaže sheet widgety ze všech instací ExcelRow
        self._delete_sheet_widgets()

        # Načte sheet widgety pro tuto instanci ExcelRow
        self._load_sheet_widgets(row_grid, key_path, path_value, self.sheet_list)

        # Nastaví správný vzhled prvního sheet btn widgetu + nastaveni state 1 = sunken pro prvni talcitko
        self.parent.sheet_widget_dataclass.sheet_btn_widgets[0].state = 1
        self.parent.sheet_widget_dataclass.sheet_btn_widgets[0].update_style()

    def _load_sheet_widgets(self, row_grid: int,
                           key_path: str,
                           path_value: str,
                           sheet_list: list
                           ) -> None:
        """ Načte sheet widgety pro daný row, uloží je do list atributu instance"""

        sheet_label = Label(self, text='Listy', padx=25)
        sheet_label.grid(column=2, row=0, sticky="e")

        self.parent.sheet_widget_dataclass.sheet_label_widgets.append(sheet_label)

        # Podle počtu listů vytvoří button widgety, každý z nich přiřadí to list atributu instance
        for n in range(self.number_of_sheets):
            sheet_btn = SheetBtnToggle(self,f"{n + 1}", key_path, path_value,row_grid,sheet_list,n)
            sheet_btn.grid(column=3 + n, row=row_grid, sticky="nw", padx=5, pady=5)

            self.parent.sheet_widget_dataclass.sheet_btn_widgets.append(sheet_btn)

    def _delete_sheet_widgets(self) -> None:
        """ Smaže všechny sheet widgety v datové třídě SheetWidgetData"""

        for widget in self.parent.sheet_widget_dataclass.sheet_btn_widgets:
            widget.destroy()

        for widget in self.parent.sheet_widget_dataclass.sheet_label_widgets:
            widget.destroy()

        self.parent.sheet_widget_dataclass.sheet_btn_widgets.clear()
        self.parent.sheet_widget_dataclass.sheet_label_widgets.clear()

class SheetBtnToggle(tk.Button):
    """ Vlastní Tkinter button fungující jako toggle přepínač + načítá konkrétní list v excelu

        Tlačítko mění svůj stav po kliknutí raised/sunken
    """
    def __init__(self, master: tk.Misc,
                 text: str,
                 key_path,
                 path_value,
                 row_grid,
                 sheet_list: list,
                 sheet_number: int,
                 **kwargs
                 ) -> None:
        super().__init__(master,text=text,width=2, **kwargs)

        self.master = master
        self.key_path = key_path
        self.path_value = path_value
        self.row_grid = row_grid
        self.sheet_list = sheet_list
        self.sheet_number = sheet_number
        self.state = 0

        self.config(command=lambda  key=key_path,
                                    path=path_value,
                                    row=row_grid,
                                    sheet=sheet_list[self.sheet_number]: (self.cycle(),
                                    self.master.load_excel(key, path, row, sheet)
                                            ))

    def cycle(self):
        """ Pro kazdy btn widget v parent datové třídě meni hodnotu state + vola funkci update_style"""

        # Kontrola pokud je state 0/rised tak se spustí cycle, jinak ne
        if self.state == 0:
            for sheet_btn in self.master.parent.sheet_widget_dataclass.sheet_btn_widgets:
                if sheet_btn.state >= 1:
                    sheet_btn.state = 0

                else:
                    sheet_btn.state += 1

                sheet_btn.update_style()

    def update_style(self):
        """ Nastaví vizuální styl tlačítka podle aktuálního stavu"""

        if self.state == 0:
            self.config(relief="raised")

        if self.state == 1:
            self.config(relief="sunken")

@dataclass
class SheetWidgetData:
    """ Datová třída pro ukládání sheet label a button widgetů"""
    sheet_btn_widgets: list
    sheet_label_widgets: list