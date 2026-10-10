import sys
import os
import pandas as pd
from PyQt5 import QtWidgets, uic, QtGui, QtCore

class TestWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        
        ui_path = os.path.join(os.path.dirname(__file__), 'mainWindow01.ui') 
        uic.loadUi(ui_path, self)

        self.logOutput.appendPlainText("--- Система инициализирована ---")

        self.scene = QtWidgets.QGraphicsScene()
        self.graphicsView.setScene(self.scene)
        # Устанавливаем привязку к верхнему левому углу
        self.graphicsView.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)

        self.exit.clicked.connect(self.close)
        self.b_load_CSV.clicked.connect(self.load_data)
        self.Clear.clicked.connect(self.clear_all)

    def load_data(self):
        path_or_url = self.txt_load_CSV.text().strip().replace('"', '')

        if not path_or_url:
            self.logOutput.appendPlainText("Ошибка: Введите путь к файлу или URL!")
            return

        self.logOutput.appendPlainText(f"Начинаю загрузку из: {path_or_url}")

        try:
            # Читаем CSV с автоопределением разделителя
            df = pd.read_csv(path_or_url, sep=None, engine='python')
            
            self.logOutput.appendPlainText(f"Успех! Колонки: {list(df.columns)}")
            
            self.fill_table(df)
            
            if 'a' in df.columns and 'b' in df.columns:
                self.draw_points(df)
            else:
                self.logOutput.appendPlainText("Колонки 'a' and 'b' не найдены.")
                self.draw_points(df, use_index=True)

        except Exception as e:
            self.logOutput.appendPlainText(f"Ошибка загрузки: {e}")

    def fill_table(self, df):
        model = QtGui.QStandardItemModel(df.shape[0], df.shape[1])
        model.setHorizontalHeaderLabels(df.columns)
        for i in range(df.shape[0]):
            for j in range(df.shape[1]):
                model.setItem(i, j, QtGui.QStandardItem(str(df.iloc[i, j])))
        self.Table.setModel(model)

    def draw_points(self, df, use_index=False):
        self.scene.clear()
        
        # Настройка пера для тонких линий (0 означает 1 пиксель независимо от зума)
        pen = QtGui.QPen(QtCore.Qt.black, 0)
        brush = QtGui.QBrush(QtCore.Qt.red)
        
        # Для маленьких координат (1, 2) нужен маленький радиус точек
        radius = 0.05 
        
        points_list = []

        # Сбор точек
        for i in range(len(df)):
            if not use_index:
                x = float(df['a'].iloc[i])
                y = float(df['b'].iloc[i])
            else:
                x = i * 10.0
                y = float(df.iloc[i, 0])
            
            current_point = QtCore.QPointF(x, y)
            points_list.append(current_point)
            
            # Рисуем точку
            self.scene.addEllipse(x - radius, y - radius, radius*2, radius*2, pen, brush)
            
        # Рисуем линии между точками
        if len(points_list) > 1:
            for i in range(len(points_list)):
                p1 = points_list[i]
                # Соединяем текущую точку со следующей (последнюю с первой для замыкания)
                p2 = points_list[(i + 1) % len(points_list)]
                self.scene.addLine(QtCore.QLineF(p1, p2), pen)
            
        # Настройка камеры: находим границы всех объектов
        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        
        # Масштабируем виджет под сцену с небольшим отступом (margins)
        rect = self.scene.sceneRect()
        margin = rect.width() * 0.1 if rect.width() > 0 else 1
        self.graphicsView.fitInView(rect.adjusted(-margin, -margin, margin, margin), QtCore.Qt.KeepAspectRatio)
        
        self.logOutput.appendPlainText("Фигуры отрисованы и соединены.")

    def clear_all(self):
        self.scene.clear()
        self.logOutput.clear()
        if self.Table.model():
            self.Table.model().clear()
        self.logOutput.appendPlainText("Все данные и экран очищены.")

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
