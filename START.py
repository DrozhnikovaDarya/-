from PyQt5 import QtWidgets, uic
from PyQt5.QtWidgets import QMessageBox
import sys




class Input_User(QtWidgets.QDialog):
    def __init__(self):
        count_marks = 0 
        dist_marks = 0
        
        super().__init__()
        uic.loadUi('start1.ui', self) 
        self.setWindowTitle("Ввод данных пользователя")
        #self.buttonBox.accepted.connect(self.process_stamps) 
        self.pushButton.clicked.connect(self.chekc) 
        
        self.count_marks = self.spinBox.value()
        self.dist_marks = self.doubleSpinBox.value()
        
    def chekc(self):
        count = self.spinBox.value()
        dist = self.doubleSpinBox.value()
                
        if count <= 0:
            QMessageBox.warning(self, "Ошибка", f"Число {count} меньше нуля!\nПожалуйста, введите число больше")
            self.spinBox.setFocus()
            
        elif dist <=0:
            QMessageBox.warning(self, "Ошибка", f"Число {dist} меньше нуля!\nПожалуйста, введите число больше")
            self.spinBox.setFocus()
            
        else:
            count_marks = count
            dist_marks = dist                       
            QMessageBox.information(self, "Данные коректны")
            self.accept()        
        
        
app = QtWidgets.QApplication(sys.argv)
window = Input_User()
window.show()
sys.exit(app.exec_())