# category_manager.py - Простой менеджер категорий
import sys
import json
import os
from pathlib import Path

try:
    from PyQt5.QtWidgets import *
    from PyQt5.QtCore import *
    from PyQt5.QtGui import *
except ImportError:
    print("Устанавливаем PyQt5...")
    os.system("pip install PyQt5")
    from PyQt5.QtWidgets import *
    from PyQt5.QtCore import *
    from PyQt5.QtGui import *

CATEGORIES_FILE = "categories.json"

def load_categories():
    """Загрузка категорий"""
    if Path(CATEGORIES_FILE).exists():
        with open(CATEGORIES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "👟 Обувь": {
            "Nike": ["Air Max", "Air Force 1", "Jordan"],
            "Adidas": ["Superstar", "Stan Smith"]
        },
        "👕 Одежда": ["Футболки", "Джинсы", "Куртки"],
        "🛠 Услуги": ["Создание сайта", "Дизайн", "SMM"]
    }

def save_categories(cats):
    """Сохранение категорий"""
    with open(CATEGORIES_FILE, 'w', encoding='utf-8') as f:
        json.dump(cats, f, indent=4, ensure_ascii=False)

class CategoryManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.categories = load_categories()
        self.init_ui()
        self.apply_dark_theme()
    
    def init_ui(self):
        self.setWindowTitle("📂 Управление категориями")
        self.setGeometry(200, 200, 900, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        
        # Левая панель - дерево категорий
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        left_layout.addWidget(QLabel("<b>Категории</b>"))
        
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Структура")
        self.tree.itemClicked.connect(self.on_select)
        left_layout.addWidget(self.tree)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        btn_add_cat = QPushButton("➕ Категория")
        btn_add_cat.clicked.connect(self.add_category)
        btn_add_sub = QPushButton("📂 Подкатегория")
        btn_add_sub.clicked.connect(self.add_subcategory)
        btn_add_item = QPushButton("📱 Элемент")
        btn_add_item.clicked.connect(self.add_item)
        btn_del = QPushButton("🗑 Удалить")
        btn_del.clicked.connect(self.delete_item)
        
        btn_layout.addWidget(btn_add_cat)
        btn_layout.addWidget(btn_add_sub)
        btn_layout.addWidget(btn_add_item)
        btn_layout.addWidget(btn_del)
        left_layout.addLayout(btn_layout)
        
        # Правая панель - редактирование
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        right_layout.addWidget(QLabel("<b>Редактирование</b>"))
        
        self.info_label = QLabel("Выберите элемент")
        self.info_label.setWordWrap(True)
        right_layout.addWidget(self.info_label)
        
        right_layout.addWidget(QLabel("Название:"))
        self.name_edit = QLineEdit()
        right_layout.addWidget(self.name_edit)
        
        btn_rename = QPushButton("✏️ Переименовать")
        btn_rename.clicked.connect(self.rename_item)
        right_layout.addWidget(btn_rename)
        
        right_layout.addStretch()
        
        # Сохранить всё
        btn_save = QPushButton("💾 Сохранить все изменения")
        btn_save.clicked.connect(self.save_all)
        btn_save.setMinimumHeight(40)
        right_layout.addWidget(btn_save)
        
        # Добавляем панели
        layout.addWidget(left_panel, 2)
        layout.addWidget(right_panel, 1)
        
        self.refresh_tree()
    
    def apply_dark_theme(self):
        self.setStyleSheet("""
            QWidget { background-color: #1e1e1e; color: #ffffff; font-size: 12px; }
            QPushButton { 
                background-color: #3a3a3a; 
                border: 1px solid #555; 
                padding: 8px; 
                border-radius: 4px; 
            }
            QPushButton:hover { background-color: #4a4a4a; }
            QLineEdit, QTreeWidget { 
                background-color: #2a2a2a; 
                border: 1px solid #555; 
                padding: 5px; 
            }
            QTreeWidget::item { padding: 5px; }
            QTreeWidget::item:selected { background-color: #2a82da; }
            QLabel { color: #ffffff; }
        """)
    
    def refresh_tree(self):
        self.tree.clear()
        for cat_name, cat_data in self.categories.items():
            cat_item = QTreeWidgetItem([cat_name])
            cat_item.setData(0, Qt.UserRole, {"type": "category", "name": cat_name})
            
            if isinstance(cat_data, dict):
                for sub_name, sub_data in cat_data.items():
                    sub_item = QTreeWidgetItem([sub_name])
                    sub_item.setData(0, Qt.UserRole, {"type": "subcategory", "name": sub_name, "parent": cat_name})
                    
                    if isinstance(sub_data, list):
                        for item_name in sub_data:
                            item_item = QTreeWidgetItem([item_name])
                            item_item.setData(0, Qt.UserRole, {"type": "item", "name": item_name, "parent": sub_name})
                            sub_item.addChild(item_item)
                    
                    cat_item.addChild(sub_item)
            elif isinstance(cat_data, list):
                for item_name in cat_data:
                    item_item = QTreeWidgetItem([item_name])
                    item_item.setData(0, Qt.UserRole, {"type": "item", "name": item_name, "parent": cat_name})
                    cat_item.addChild(item_item)
            
            self.tree.addTopLevelItem(cat_item)
        self.tree.expandAll()
    
    def on_select(self, item):
        data = item.data(0, Qt.UserRole)
        if data:
            self.current_data = data
            self.info_label.setText(f"Тип: {data['type']}\nТекущее название: {data['name']}")
            self.name_edit.setText(data['name'])
    
    def add_category(self):
        name, ok = QInputDialog.getText(self, "Новая категория", "Название:")
        if ok and name:
            if name not in self.categories:
                # Спрашиваем тип
                items = ["С подкатегориями (словарь)", "Простой список"]
                choice, ok2 = QInputDialog.getItem(self, "Тип", "Выберите тип:", items, 0, False)
                if ok2:
                    if choice == items[0]:
                        self.categories[name] = {}
                    else:
                        self.categories[name] = []
                    self.refresh_tree()
            else:
                QMessageBox.warning(self, "Ошибка", "Такая категория уже есть")
    
    def add_subcategory(self):
        item = self.tree.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите категорию")
            return
        
        data = item.data(0, Qt.UserRole)
        if not data or data['type'] != 'category':
            QMessageBox.warning(self, "Ошибка", "Выберите категорию (верхний уровень)")
            return
        
        cat_name = data['name']
        if not isinstance(self.categories[cat_name], dict):
            self.categories[cat_name] = {}
        
        name, ok = QInputDialog.getText(self, "Новая подкатегория", f"Подкатегория для {cat_name}:")
        if ok and name:
            if name not in self.categories[cat_name]:
                items = ["С элементами (словарь)", "Простой список"]
                choice, ok2 = QInputDialog.getItem(self, "Тип", "Выберите тип:", items, 0, False)
                if ok2:
                    if choice == items[0]:
                        self.categories[cat_name][name] = {}
                    else:
                        self.categories[cat_name][name] = []
                    self.refresh_tree()
            else:
                QMessageBox.warning(self, "Ошибка", "Такая подкатегория уже есть")
    
    def add_item(self):
        item = self.tree.currentItem()
        if not item:
            QMessageBox.warning(self, "Ошибка", "Выберите категорию или подкатегорию")
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        name, ok = QInputDialog.getText(self, "Новый элемент", "Название:")
        if not ok or not name:
            return
        
        if data['type'] == 'category':
            cat_name = data['name']
            if isinstance(self.categories[cat_name], list):
                self.categories[cat_name].append(name)
            else:
                QMessageBox.warning(self, "Ошибка", "Эта категория содержит подкатегории")
                return
        elif data['type'] == 'subcategory':
            cat_name = data['parent']
            sub_name = data['name']
            if isinstance(self.categories[cat_name][sub_name], list):
                self.categories[cat_name][sub_name].append(name)
            else:
                QMessageBox.warning(self, "Ошибка", "Эта подкатегория содержит элементы")
                return
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите категорию или подкатегорию")
            return
        
        self.refresh_tree()
    
    def delete_item(self):
        item = self.tree.currentItem()
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        reply = QMessageBox.question(self, "Подтверждение", 
            f"Удалить '{data['name']}'?", 
            QMessageBox.Yes | QMessageBox.No)
        
        if reply != QMessageBox.Yes:
            return
        
        if data['type'] == 'category':
            del self.categories[data['name']]
        elif data['type'] == 'subcategory':
            del self.categories[data['parent']][data['name']]
        elif data['type'] == 'item':
            if 'parent' in data:
                parent = data['parent']
                # Ищем где находится
                for cat_name, cat_data in self.categories.items():
                    if isinstance(cat_data, dict):
                        if parent in cat_data:
                            if isinstance(cat_data[parent], list):
                                cat_data[parent].remove(data['name'])
                            break
                    elif isinstance(cat_data, list):
                        if cat_name == parent:
                            cat_data.remove(data['name'])
                            break
        
        self.refresh_tree()
    
    def rename_item(self):
        item = self.tree.currentItem()
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        new_name = self.name_edit.text().strip()
        if not new_name:
            return
        
        old_name = data['name']
        
        if data['type'] == 'category':
            self.categories[new_name] = self.categories.pop(old_name)
        elif data['type'] == 'subcategory':
            cat_name = data['parent']
            self.categories[cat_name][new_name] = self.categories[cat_name].pop(old_name)
        elif data['type'] == 'item':
            # Обновляем в соответствующем списке
            for cat_name, cat_data in self.categories.items():
                if isinstance(cat_data, dict):
                    for sub_name, sub_data in cat_data.items():
                        if isinstance(sub_data, list) and old_name in sub_data:
                            idx = sub_data.index(old_name)
                            sub_data[idx] = new_name
                            break
                elif isinstance(cat_data, list) and old_name in cat_data:
                    idx = cat_data.index(old_name)
                    cat_data[idx] = new_name
                    break
        
        self.refresh_tree()
    
    def save_all(self):
        save_categories(self.categories)
        QMessageBox.information(self, "Успех", "Категории сохранены!\nПерезапустите бота для применения.")

def main():
    app = QApplication(sys.argv)
    window = CategoryManager()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()