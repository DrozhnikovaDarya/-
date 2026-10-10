from PyQt5 import QtWidgets, uic
from PyQt5.QtWidgets import QMessageBox
import sys




class Input_User(QtWidgets.QDialog):
    def __init__(self):
        
        super().__init__()
        uic.loadUi('start1.ui', self) 
        self.setWindowTitle("Ввод данных пользователя")
        
        #загрка необходимых данных

    def chekc(self):
        #проверка данных (введены ли корректно)
        a=0

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        #
        super().__init__()
        uic.loadUi('mainWindow.ui', self) 
        self.setWindowTitle("Таблица с чертежом")
        
        # Обращаемся через имя, заданное в Qt Designer
        self.table = self.ui.main_Table 
        
        # Настройка таблицы
        self.TABLE()
        
        self.Clear.clicked.connect(self.CLEAR) 
        self.Exit.clicked.connect(self.EXIT) 
        self.b_load_CSV.clicked.connect(self.LOAD_CSV) 

             
        
    def TABLE(self):
        #вывод таблицы
        a=0
    def CLEAR(self):
        #очистка
        a=0
    def EXIT(self):
        #кнока выход
        a=0
    def LOAD_CSV(self):
        #подрузка файла
        a=0
        
        
#сначала вывод окна Input_User далее MainWindow
#после рраббота произзводится в MainWindow
