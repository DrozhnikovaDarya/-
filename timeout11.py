import sys
import os
import glob
import sqlite3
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

        # Создаем папку под базы данных, если её нет
        self.db_dir = os.path.join(os.path.dirname(__file__), 'databases')
        os.makedirs(self.db_dir, exist_ok=True)

        # Текущая активная база данных (по умолчанию)
        self.current_db_name = "default.db"
        self.db_path = os.path.join(self.db_dir, self.current_db_name)

        # Модификация интерфейса под управление базами данных
        self.init_db_ui_controls()

        if hasattr(self, 'graphicsView'):
            self.old_view = self.graphicsView
            self.graphicsView = ZoomableGraphicsView()
            parent_layout = self.verticalLayout_2 
            parent_layout.replaceWidget(self.old_view, self.graphicsView)
            self.old_view.deleteLater()

        self.logOutput.appendPlainText("--- Система инициализирована ---")

        # Первичное сканирование папки с базами
        self.refresh_db_list()

        self.scene = QtWidgets.QGraphicsScene()
        self.graphicsView.setScene(self.scene)

        self.exit.clicked.connect(self.close)
        self.b_load_CSV.clicked.connect(self.load_data)
        self.Clear.clicked.connect(self.clear_all)

    def init_db_ui_controls(self):
        """Динамически врезает блок управления базами данных в интерфейс."""
        # Создаем контейнер и элементы
        self.db_group = QtWidgets.QGroupBox("Управление базами данных (Проекты)")
        layout = QtWidgets.QHBoxLayout()

        self.db_selector = QtWidgets.QComboBox()
        self.db_selector.currentIndexChanged.connect(self.on_db_changed)

        self.btn_new_db = QtWidgets.QPushButton("Новая БД")
        self.btn_new_db.clicked.connect(self.create_new_database)

        self.btn_delete_db = QtWidgets.QPushButton("Удалить БД")
        self.btn_delete_db.clicked.connect(self.delete_current_database)

        # Упаковываем в строку
        layout.addWidget(self.db_selector, stretch=2)
        layout.addWidget(self.btn_new_db)
        layout.addWidget(self.btn_delete_db)
        self.db_group.setLayout(layout)

        # Вставляем блок в самое начало левой панели (над таблицей)
        # Если в дизайнере у тебя там нет лейаута, временно кидаем в центральный виджет
        # Самое правильное решение — добавить этот код, чтобы он не ломал структуру
        if hasattr(self, 'verticalLayout'):
            self.verticalLayout.insertWidget(0, self.db_group)
        else:
            # На случай, если структура лейаутов отличается
            self.centralwidget.layout().addWidget(self.db_group)

    def refresh_db_list(self):
        """Сканирует папку databases и обновляет выпадающий список."""
        self.db_selector.blockSignals(True)
        self.db_selector.clear()

        # Ищем все файлы .db в подпапке
        db_files = [os.path.basename(f) for f in glob.glob(os.path.join(self.db_dir, "*.db"))]

        if not db_files:
            # Если папка пуста, создаем дефолтную базу
            db_files = ["default.db"]
            open(os.path.join(self.db_dir, "default.db"), 'w').close()

        self.db_selector.addItems(db_files)

        # Устанавливаем маркер на текущую базу
        if self.current_db_name in db_files:
            self.db_selector.setCurrentText(self.current_db_name)
        else:
            self.db_selector.setCurrentIndex(0)
            self.current_db_name = self.db_selector.currentText()
            self.db_path = os.path.join(self.db_dir, self.current_db_name)

        self.db_selector.blockSignals(False)
        self.logOutput.appendPlainText(f"🗄️ Активный проект БД: {self.current_db_name}")

    def on_db_changed(self):
        """Срабатывает при выборе другой БД в списке."""
        self.current_db_name = self.db_selector.currentText()
        self.db_path = os.path.join(self.db_dir, self.current_db_name)
        self.logOutput.appendPlainText(f"🔄 Переключено на базу данных: {self.current_db_name}")
        # При переключении проекта разумно очистить экран
        self.clear_all()

    def create_new_database(self):
        """Задел под создание новой БД: запрашивает имя у пользователя."""
        name, ok = QtWidgets.QInputDialog.getText(self, "Новый проект", "Введите имя базы данных (без .db):")
        if ok and name.strip():
            filename = f"{name.strip()}.db"
            full_path = os.path.join(self.db_dir, filename)

            # Создаем пустой файл БД
            conn = sqlite3.connect(full_path)
            conn.close()

            self.current_db_name = filename
            self.db_path = full_path
            self.refresh_db_list()
            self.logOutput.appendPlainText(f"✨ Создана новая база данных: {filename}")

    def delete_current_database(self):
        """Задел под удаление текущей БД с подтверждением."""
        reply = QtWidgets.QMessageBox.question(
            self, "Удаление", f"Вы уверены, что хотите полностью удалить проект {self.current_db_name}?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )

        if reply == QtWidgets.QMessageBox.Yes:
            try:
                # На всякий случай закрываем соединения и удаляем файл
                if os.path.exists(self.db_path):
                    os.remove(self.db_path)
                self.logOutput.appendPlainText(f"🗑️ База данных {self.current_db_name} удалена.")
                self.refresh_db_list()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, "Ошибка", f"Не удалось удалить файл: {e}")

    def get_next_table_name(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()

        if 'etalon' not in tables:
            return 'etalon'

        cycle_count = sum(1 for t in tables if t.startswith('cycle_'))
        return f'cycle_{cycle_count + 1}'

    def save_dataframe_to_db(self, df, table_name):
        conn = sqlite3.connect(self.db_path)
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        conn.close()
        self.logOutput.appendPlainText(f"💾 Сохранено в {self.current_db_name} -> таблица '{table_name}'")

    def load_etalon_from_db(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='etalon';")
            if not cursor.fetchone():
                conn.close()
                return None

            df_etalon = pd.read_sql_query("SELECT * FROM etalon", conn)
            conn.close()
            return df_etalon
        except Exception as e:
            self.logOutput.appendPlainText(f"⚠️ Ошибка чтения эталона: {e}")
            return None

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
                break
            except (UnicodeDecodeError, Exception):
                continue

        if df is None:
            self.logOutput.appendPlainText("❌ Ошибка: Не удалось подобрать кодировку для этого CSV.")
            return

        try:
            self.fill_table(df)

            target_table = self.get_next_table_name()
            df_etalon = self.load_etalon_from_db()
            self.save_dataframe_to_db(df, target_table)

            if target_table == 'etalon':
                self.logOutput.appendPlainText("👑 Это первый файл в текущей БД. Он назначен эталоном.")
            else:
                self.logOutput.appendPlainText(f"🔄 Сравниваю с эталоном из {self.current_db_name}...")

            if 'a' in df.columns and 'b' in df.columns and 'h' in df.columns:
                self.draw_points(df, df_etalon, use_index=False)
            else:
                self.logOutput.appendPlainText("ℹ️ Колонки 'a', 'b' и 'h' не найдены, использую индекс.")
                self.draw_points(df, None, use_index=True)

        except Exception as e:
            self.logOutput.appendPlainText(f"❌ Ошибка обработки данных: {e}")

    def fill_table(self, df):
        model = QtGui.QStandardItemModel(*df.shape)
        model.setHorizontalHeaderLabels(df.columns)
        for i in range(df.shape):
            for j in range(df.shape):
                model.setItem(i, j, QtGui.QStandardItem(str(df.iloc[i, j])))
        self.Table.setModel(model)

    def draw_points(self, df, df_etalon, use_index=False):
        self.scene.clear()
        self.graphicsView.resetTransform()

        pen = QtGui.QPen(QtCore.Qt.black, 0)
        radius = 0.05 
        points_list = []

        brush_green = QtGui.QBrush(QtCore.Qt.green)
        brush_blue = QtGui.QBrush(QtCore.Qt.blue)
        brush_red = QtGui.QBrush(QtCore.Qt.red)

        errors_found = 0

        for i in range(len(df)):
            x = float(df['a'].iloc[i]) if not use_index else float(i * 10)
            y = float(df['b'].iloc[i]) if not use_index else float(df.iloc[i, 0])
            h_val = float(df['h'].iloc[i]) if not use_index and 'h' in df.columns else 0.0

            p = QtCore.QPointF(x, y)
            points_list.append(p)

            current_brush = brush_green

            if df_etalon is not None and i < len(df_etalon) and not use_index:
                x_et = float(df_etalon['a'].iloc[i])
                y_et = float(df_etalon['b'].iloc[i])
                h_et = float(df_etalon['h'].iloc[i]) if 'h' in df_etalon.columns else 0.0

                diff_x = abs(x - x_et)
                diff_y = abs(y - y_et)
                diff_h = abs(h_val - h_et)

                max_diff = max(diff_x, diff_y, diff_h)

                if max_diff >= 0.25:
                    current_brush = brush_red
                    self.logOutput.appendPlainText(f"🚨 Строка {i+1}: КРИТИЧЕСКОЕ отклонение ({max_diff:.2f})")
                    errors_found += 1
                elif max_diff >= 0.01:
                    current_brush = brush_blue
                    self.logOutput.appendPlainText(f"⚠️ Строка {i+1}: Предупреждение ({max_diff:.2f})")
                    errors_found += 1

            ellipse_item = QtWidgets.QGraphicsEllipseItem(x - radius, y - radius, radius*2, radius*2)
            ellipse_item.setPen(pen)
            ellipse_item.setBrush(current_brush)
            ellipse_item.setData(0, h_val)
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
        self.logOutput.appendPlainText("🧹 Экран очищен.")

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
