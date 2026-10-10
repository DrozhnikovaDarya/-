import sys
import os
import pandas as pd
from PyQt5 import QtWidgets, uic, QtGui, QtCore

# Класс холста с поддержкой Зума и Таскания
class ZoomableGraphicsView(QtWidgets.QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRenderHint(QtGui.QPainter.Antialiasing)
        self.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setInteractive(True)

    def wheelEvent(self, event):
        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor
        if event.angleDelta().y() > 0:
            zoom_factor = zoom_in_factor
        else:
            zoom_factor = zoom_out_factor
        self.scale(zoom_factor, zoom_factor)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)
        super().mousePressEvent(event)

class TestWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        ui_path = os.path.join(os.path.dirname(__file__), 'mainWindow01.ui') 
        uic.loadUi(ui_path, self)

        if hasattr(self, 'graphicsView'):
            self.old_view = self.graphicsView
            self.graphicsView = ZoomableGraphicsView()
            parent_layout = self.verticalLayout_2 
            parent_layout.replaceWidget(self.old_view, self.graphicsView)
            self.old_view.deleteLater()

        self.logOutput.appendPlainText("--- Система инициализирована ---")

        self.scene = QtWidgets.QGraphicsScene()
        self.graphicsView.setScene(self.scene)

        self.exit.clicked.connect(self.close)
        self.b_load_CSV.clicked.connect(self.load_data)
        self.Clear.clicked.connect(self.clear_all)

    def load_data(self):
        raw_input = self.txt_load_CSV.text().strip()
        path_or_url = raw_input.replace('"', '').replace('\u202a', '').replace('\u202d', '')

        if not path_or_url:
            self.logOutput.appendPlainText("⚠️ Ошибка: Введите путь или URL!")
            return

        self.logOutput.appendPlainText(f"Попытка загрузки: {os.path.basename(path_or_url)}")

        encodings = ['utf-8-sig', 'utf-16', 'cp1251']
        df = None

        for enc in encodings:
            try:
                df = pd.read_csv(path_or_url, sep=None, engine='python', encoding=enc, decimal=',')
                self.logOutput.appendPlainText(f"✅ Успешно прочитано в кодировке: {enc}")
                break
            except (UnicodeDecodeError, Exception):
                continue

        if df is None:
            self.logOutput.appendPlainText("❌ Ошибка: Не удалось подобрать кодировку для этого CSV.")
            return

        try:
            self.logOutput.appendPlainText(f"📊 Прочитано строк: {len(df)}")
            self.fill_table(df)

            # Проверяем наличие всех трех колонок: a, b и h
            if 'a' in df.columns and 'b' in df.columns and 'h' in df.columns:
                self.draw_points(df)
            else:
                self.logOutput.appendPlainText("ℹ️ Колонки 'a', 'b' и 'h' не найдены одновременно, использую индекс.")
                self.draw_points(df, use_index=True)

        except Exception as e:
            self.logOutput.appendPlainText(f"❌ Ошибка обработки данных: {e}")

    def fill_table(self, df):
        model = QtGui.QStandardItemModel(df.shape[0], df.shape[1])
        model.setHorizontalHeaderLabels(df.columns)
        for i in range(df.shape[0]):
            for j in range(df.shape[1]):
                model.setItem(i, j, QtGui.QStandardItem(str(df.iloc[i, j])))
        self.Table.setModel(model)

    def draw_points(self, df, use_index=False):
        self.scene.clear()
        self.graphicsView.resetTransform()

        pen = QtGui.QPen(QtCore.Qt.black, 0)
        brush = QtGui.QBrush(QtCore.Qt.red)
        radius = 0.05 
        points_list = []

        for i in range(len(df)):
            x = float(df['a'].iloc[i]) if not use_index else float(i * 10)
            y = float(df['b'].iloc[i]) if not use_index else float(df.iloc[i, 0])

            # Забираем значение h, если оно есть, иначе ставим 0
            h_val = float(df['h'].iloc[i]) if not use_index and 'h' in df.columns else 0.0

            p = QtCore.QPointF(x, y)
            points_list.append(p)

            # Создаем точку как отдельный объект
            ellipse_item = QtWidgets.QGraphicsEllipseItem(x - radius, y - radius, radius*2, radius*2)
            ellipse_item.setPen(pen)
            ellipse_item.setBrush(brush)

            # Сохраняем значение h внутрь самого графического объекта под ключом 0
            ellipse_item.setData(0, h_val)

            # Добавляем точку на сцену
            self.scene.addItem(ellipse_item)

        if len(points_list) > 1:
            for i in range(len(points_list)):
                p1, p2 = points_list[i], points_list[(i + 1) % len(points_list)]
                self.scene.addLine(QtCore.QLineF(p1, p2), pen)

        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self.graphicsView.fitInView(self.scene.sceneRect(), QtCore.Qt.KeepAspectRatio)

    def clear_all(self):
        self.scene.clear()
        self.logOutput.clear()
        if self.Table.model():
            self.Table.model().clear()
        self.logOutput.appendPlainText("🧹 Очищено.")

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
