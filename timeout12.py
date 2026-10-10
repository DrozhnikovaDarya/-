import sys
import os
import glob
import sqlite3
import pandas as pd
from PyQt5 import QtWidgets, uic, QtGui, QtCore

# =====================================================================
# 1. КОМПОНЕНТ ХОЛСТА (ИНТЕРФЕЙС И ГРАФИКА)
# =====================================================================
class ZoomableGraphicsView(QtWidgets.QGraphicsView):
    """Кастомный виджет холста с поддержкой зума и панорамирования."""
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
        zoom_factor = zoom_in_factor if event.angleDelta().y() > 0 else zoom_out_factor
        self.scale(zoom_factor, zoom_factor)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.setDragMode(QtWidgets.QGraphicsView.ScrollHandDrag)
        super().mousePressEvent(event)


# =====================================================================
# 2. СЛОЙ РАБОТЫ С БАЗОЙ ДАННЫХ (БИЗНЕС-ЛОГИКА)
# =====================================================================
class DatabaseManager:
    """Класс для управления файлами SQLite и изолированными проектами."""
    def __init__(self, db_directory):
        self.db_dir = db_directory
        os.makedirs(self.db_dir, exist_ok=True)
        self.current_db_name = "default.db"
        self.db_path = os.path.join(self.db_dir, self.current_db_name)
        self._ensure_default_db()

    def _ensure_default_db(self):
        """Гарантирует наличие хотя бы дефолтной базы."""
        if not os.path.exists(self.db_path):
            conn = sqlite3.connect(self.db_path)
            conn.close()

    def get_available_databases(self):
        """Сканирует директорию и возвращает список всех проектов."""
        db_files = [os.path.basename(f) for f in glob.glob(os.path.join(self.db_dir, "*.db"))]
        return db_files if db_files else ["default.db"]

    def change_database(self, db_name):
        """Переключает контекст менеджера на другую БД."""
        if not db_name.endswith('.db'):
            db_name += '.db'
        self.current_db_name = db_name
        self.db_path = os.path.join(self.db_dir, self.current_db_name)
        return self.current_db_name

    def create_database(self, db_name):
        """Создает новый независимый файл базы данных."""
        filename = f"{db_name.strip()}.db" if not db_name.endswith('.db') else db_name.strip()
        full_path = os.path.join(self.db_dir, filename)
        conn = sqlite3.connect(full_path)
        conn.close()
        return filename

    def delete_database(self, db_name):
        """Удаляет файл выбранной БД с диска."""
        target_path = os.path.join(self.db_dir, db_name)
        if os.path.exists(target_path):
            os.remove(target_path)
            return True
        return False

    def get_next_table_name(self):
        """Определяет, чем является новая запись: etalon или порядковый цикл."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()

        if 'etalon' not in tables:
            return 'etalon'
        
        cycle_count = sum(1 for t in tables if t.startswith('cycle_'))
        return f'cycle_{cycle_count + 1}'

    def save_dataframe(self, df, table_name):
        """Записывает структурированные данные DataFrame в SQLite."""
        conn = sqlite3.connect(self.db_path)
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        conn.close()

    def load_etalon(self):
        """Извлекает таблицу эталона из текущей активной БД."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='etalon';")
        if not cursor.fetchone():
            conn.close()
            return None
        df_etalon = pd.read_sql_query("SELECT * FROM etalon", conn)
        conn.close()
        return df_etalon


# =====================================================================
# 3. СЛОЙ АНАЛИЗА И ОБРАБОТКИ ДАННЫХ (МАТЕМАТИКА)
# =====================================================================
class MeasurementAnalyzer:
    """Класс для разбора файловых структур и вычисления геометрических дельт."""
    @staticmethod
    def parse_csv(path_or_url):
        """Читает CSV с автоподбором кодировок и локальных разделителей Excel."""
        encodings = ['utf-8-sig', 'utf-16', 'cp1251']
        for enc in encodings:
            try:
                return pd.read_csv(path_or_url, sep=None, engine='python', encoding=enc, decimal=',')
            except (UnicodeDecodeError, Exception):
                continue
        return None

    @staticmethod
    def calculate_deviation(current_row, etalon_row):
        """Вычисляет максимальное абсолютное отклонение по трем осям (a, b, h)."""
        diff_x = abs(float(current_row['a']) - float(etalon_row['a']))
        diff_y = abs(float(current_row['b']) - float(etalon_row['b']))
        diff_h = abs(float(current_row['h']) - float(etalon_row['h']))
        return max(diff_x, diff_y, diff_h)


# =====================================================================
# 4. СЛОЙ ОТОБРАЖЕНИЯ (ГЛАВНОЕ ОКНО ИНТЕРФЕЙСА)
# =====================================================================
class TestWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        
        ui_path = os.path.join(os.path.dirname(__file__), 'mainWindow01.ui') 
        uic.loadUi(ui_path, self)

        # Инкапсулируем менеджер баз данных в отдельный объект
        db_directory = os.path.join(os.path.dirname(__file__), 'databases')
        self.db_manager = DatabaseManager(db_directory)

        # Переназначаем графический холст
        if hasattr(self, 'graphicsView'):
            self.old_view = self.graphicsView
            self.graphicsView = ZoomableGraphicsView()
            self.verticalLayout_2.replaceWidget(self.old_view, self.graphicsView)
            self.old_view.deleteLater()

        self.scene = QtWidgets.QGraphicsScene()
        self.graphicsView.setScene(self.scene)

        # Логика стартовых уведомлений
        self.logOutput.appendPlainText("--- Система инициализирована ---")
        self.logOutput.appendPlainText(f"🗄️ Проект по умолчанию: {self.db_manager.current_db_name}")
        self.logOutput.appendPlainText("📈 Математическая ориентация: Ось Y инвертирована (вверх).")

        # Сигналы элементов UI
        self.exit.clicked.connect(self.close)
        self.b_load_CSV.clicked.connect(self.handle_data_loading)
        self.Clear.clicked.connect(self.clear_all)

    # === ИНТЕРФЕЙСНЫЕ МЕТОДЫ ДЛЯ ТВОИХ БУДУЩИХ КНОПОК УПРАВЛЕНИЯ ПРОЕКТАМИ ===
    
    def ui_change_project(self, db_name):
        """Слот для подключения к сигналу твоего будущего QComboBox."""
        active_db = self.db_manager.change_database(db_name)
        self.logOutput.appendPlainText(f"🔄 Проект изменен на: {active_db}")
        self.clear_all()

    def ui_create_project(self, project_name):
        """Слот для подключения к твоей будущей кнопке 'Создать проект'."""
        if project_name.strip():
            new_db = self.db_manager.create_database(project_name)
            self.logOutput.appendPlainText(f"✨ Создан новый проект БД: {new_db}")
            self.ui_change_project(new_db)

    def ui_delete_project(self, project_name):
        """Слот для подключения к твоей будущей кнопке 'Удалить проект'."""
        if self.db_manager.delete_database(project_name):
            self.logOutput.appendPlainText(f"🗑️ Проект {project_name} успешно удален.")
            if project_name == self.db_manager.current_db_name:
                self.ui_change_project("default.db")

    # === ОСНОВНОЙ РАБОЧИЙ ПРОЦЕСС ОКНА ===

    def handle_data_loading(self):
        raw_input = self.txt_load_CSV.text().strip()
        path_or_url = raw_input.replace('"', '').replace('\u202a', '').replace('\u202d', '')

        if not path_or_url:
            self.logOutput.appendPlainText("⚠️ Ошибка: Введите путь или URL!")
            return

        self.logOutput.appendPlainText(f"Попытка загрузки: {os.path.basename(path_or_url)}")

        # Вызываем парсер из аналитического класса
        df = MeasurementAnalyzer.parse_csv(path_or_url)

        if df is None:
            self.logOutput.appendPlainText("❌ Ошибка: Не удалось прочитать CSV. Проверьте кодировку/структуру.")
            return

        try:
            self.fill_table(df)

            # Делегируем работу с названиями таблиц и сохранением менеджеру БД
            target_table = self.db_manager.get_next_table_name()
            df_etalon = self.db_manager.load_etalon()
            self.db_manager.save_dataframe(df, target_table)

            if target_table == 'etalon':
                self.logOutput.appendPlainText(f"👑 Файл сохранен как БАЗОВЫЙ ЭТАЛОН в '{self.db_manager.current_db_name}'.")
            else:
                self.logOutput.appendPlainText(f"🔄 Записан '{target_table}'. Провожу сравнительный анализ...")

            # Проверка колонок и отрисовка
            has_valid_columns = all(col in df.columns for col in ['a', 'b', 'h'])
            self.draw_geometry(df, df_etalon if has_valid_columns else None, use_index=not has_valid_columns)

        except Exception as e:
            self.logOutput.appendPlainText(f"❌ Ошибка обработки данных: {e}")

    def fill_table(self, df):
        model = QtGui.QStandardItemModel(*df.shape)
        model.setHorizontalHeaderLabels(df.columns)
        for i in range(df.shape[0]):
            for j in range(df.shape[1]):
                model.setItem(i, j, QtGui.QStandardItem(str(df.iloc[i, j])))
        self.Table.setModel(model)

    def draw_geometry(self, df, df_etalon, use_index=False):
        self.scene.clear()
        self.graphicsView.resetTransform()

        pen = QtGui.QPen(QtCore.Qt.black, 0)
        radius = 0.05 
        points_list = []

        brushes = {
            "green": QtGui.QBrush(QtCore.Qt.green),
            "blue": QtGui.QBrush(QtCore.Qt.blue),
            "red": QtGui.QBrush(QtCore.Qt.red)
        }

        for i in range(len(df)):
            x = float(df['a'].iloc[i]) if not use_index else float(i * 10)
            y = -float(df['b'].iloc[i]) if not use_index else -float(df.iloc[i, 0])
            h_val = float(df['h'].iloc[i]) if not use_index and 'h' in df.columns else 0.0

            points_list.append(QtCore.QPointF(x, y))
            current_brush = brushes["green"]

            # Передаем расчет отклонений в выделенный класс математики
            if df_etalon is not None and i < len(df_etalon) and not use_index:
                max_diff = MeasurementAnalyzer.calculate_deviation(df.iloc[i], df_etalon.iloc[i])

                if max_diff >= 0.25:
                    current_brush = brushes["red"]
                    self.logOutput.appendPlainText(f"🚨 Строка {i+1}: КРИТИЧЕСКОЕ отклонение ({max_diff:.2f})")
                elif max_diff >= 0.01:
                    current_brush = brushes["blue"]
                    self.logOutput.appendPlainText(f"⚠️ Строка {i+1}: Предупреждение ({max_diff:.2f})")

            ellipse_item = QtWidgets.QGraphicsEllipseItem(x - radius, y - radius, radius*2, radius*2)
            ellipse_item.setPen(pen)
            ellipse_item.setBrush(current_brush)
            ellipse_item.setData(0, h_val)
            self.scene.addItem(ellipse_item)

        if len(points_list) > 1:
            for i in range(len(points_list)):
                self.scene.addLine(QtCore.QLineF(points_list[i], points_list[(i + 1) % len(points_list)]), pen)

        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self.graphicsView.fitInView(self.scene.sceneRect(), QtCore.Qt.KeepAspectRatio)

    def clear_all(self):
        self.scene.clear()
        self.logOutput.clear()
        self.txt_load_CSV.clear()
        
        if self.Table.model():
            self.Table.model().clear()
        self.logOutput.appendPlainText("🧹 Экран и таблица очищены.")

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
