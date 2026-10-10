import sys
import os
import pandas as pd
from PyQt5 import QtWidgets, uic, QtGui, QtCore

# Улучшенный класс для зума и таскания
class ZoomableGraphicsView(QtWidgets.QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRenderHint(QtGui.QPainter.Antialiasing)
        # Масштаб следует за мышкой
        self.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)
        # Включаем интерактивность
        self.setInteractive(True)
        # Скрываем полосы прокрутки для красоты
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)

    def wheelEvent(self, event):
        zoom_in_factor = 1.25
        zoom_out_factor = 1 / zoom_in_factor
        if event.angleDelta().y() > 0:
            zoom_factor = zoom_in_factor
        else:
            zoom_factor = zoom_out_factor
        self.scale(zoom_factor, zoom_factor)

    def mousePressEvent(self, event):
        # Если зажата ПРАВАЯ кнопка или КОЛЕСИКО — включаем режим перетаскивания
        if event.button() in [QtCore.Qt.RightButton, QtCore.Qt.MiddleButton]:
            self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)
            # Создаем фиктивное событие левой кнопки, чтобы встроенный механизм "руки" сработал
            fake_event = QtGui.QMouseEvent(event.type(), event.pos(), QtCore.Qt.LeftButton,
                                           QtCore.Qt.LeftButton, event.modifiers())
            super().mousePressEvent(fake_event)
        else:
            self.setDragMode(QtWidgets.QGraphicsView.NoDrag)
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        # Выключаем режим перетаскивания при отпускании
        if event.button() in [QtCore.Qt.RightButton, QtCore.Qt.MiddleButton]:
            fake_event = QtGui.QMouseEvent(event.type(), event.pos(), QtCore.Qt.LeftButton,
                                           QtCore.Qt.LeftButton, event.modifiers())
            super().mouseReleaseEvent(fake_event)
            self.setDragMode(QtWidgets.QGraphicsView.NoDrag)
        else:
            super().mouseReleaseEvent(event)

class TestWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        ui_path = os.path.join(os.path.dirname(__file__), 'mainWindow01.ui') 
        uic.loadUi(ui_path, self)

        # Подменяем стандартный виджет на наш
        self.old_view = self.graphicsView
        self.graphicsView = ZoomableGraphicsView()
        self.verticalLayout_2.replaceWidget(self.old_view, self.graphicsView)
        self.old_view.deleteLater()

        self.logOutput.appendPlainText("--- Система инициализирована ---")
        self.logOutput.appendPlainText("Управление: Колесико - Зум, ПКМ или Колесико (зажать) - Таскать.")

        self.scene = QtWidgets.QGraphicsScene()
        self.graphicsView.setScene(self.scene)

        self.exit.clicked.connect(self.close)
        self.b_load_CSV.clicked.connect(self.load_data)
        self.Clear.clicked.connect(self.clear_all)

    def load_data(self):
        raw_input = self.txt_load_CSV.text().strip()
        path_or_url = raw_input.replace('"', '').replace('\u202a', '').replace('\u202d', '')

        if not path_or_url:
            self.logOutput.appendPlainText("Ошибка: Путь пуст!")
            return

        try:
            df = pd.read_csv(path_or_url, sep=None, engine='python')
            self.logOutput.appendPlainText(f"Успех! Файл: {os.path.basename(path_or_url)}")

            self.fill_table(df)

            if 'a' in df.columns and 'b' in df.columns:
                self.draw_points(df)
            else:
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
        self.graphicsView.resetTransform()

        pen = QtGui.QPen(QtCore.Qt.black, 0)
        brush = QtGui.QBrush(QtCore.Qt.red)
        radius = 0.05 
        points_list = []

        for i in range(len(df)):
            x = float(df['a'].iloc[i]) if not use_index else float(i * 10)
            y = float(df['b'].iloc[i]) if not use_index else float(df.iloc[i, 0])
            p = QtCore.QPointF(x, y)
            points_list.append(p)
            self.scene.addEllipse(x - radius, y - radius, radius*2, radius*2, pen, brush)

        if len(points_list) > 1:
            for i in range(len(points_list)):
                p1, p2 = points_list[i], points_list[(i + 1) % len(points_list)]
                self.scene.addLine(QtCore.QLineF(p1, p2), pen)

        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self.graphicsView.fitInView(self.scene.sceneRect(), QtCore.Qt.KeepAspectRatio)

    def clear_all(self):
        self.scene.clear()
        self.logOutput.clear()
        if self.Table.model(): self.Table.model().clear()
        self.logOutput.appendPlainText("Экран очищен.")

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
