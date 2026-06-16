import pymysql
import psycopg2
import pyodbc
import getpass
from typing import Dict, Any, List, Tuple
import sys

class SQLQueryExecutor:
    def __init__(self, db_type: str):
        """
        Инициализация исполнителя SQL-запросов
        
        Args:
            db_type: Тип базы данных ('mysql', 'postgresql', 'mssql')
        """
        self.db_type = db_type.lower()
        self.connection = None
        
    def connect(self, host: str, username: str, password: str, database: str = None, port: int = None):
        """
        Подключение к удаленному серверу БД
        
        Args:
            host: Адрес сервера
            username: Имя пользователя
            password: Пароль
            database: Название базы данных (опционально)
            port: Порт (опционально)
        """
        try:
            if self.db_type == 'mysql':
                port = port or 3306
                self.connection = pymysql.connect(
                    host=host,
                    user=username,
                    password=password,
                    database=database,
                    port=port,
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor
                )
                
            elif self.db_type == 'postgresql':
                port = port or 5432
                self.connection = psycopg2.connect(
                    host=host,
                    user=username,
                    password=password,
                    dbname=database,
                    port=port
                )
                
            elif self.db_type == 'mssql':
                port = port or 1433
                conn_str = (
                    f'DRIVER={{ODBC Driver 17 for SQL Server}};'
                    f'SERVER={host},{port};'
                    f'DATABASE={database};'
                    f'UID={username};'
                    f'PWD={password}'
                )
                self.connection = pyodbc.connect(conn_str)
                
            else:
                raise ValueError(f"Неподдерживаемый тип БД: {self.db_type}")
                
            print(f"✓ Успешное подключение к {host}")
            return True
            
        except Exception as e:
            print(f"✗ Ошибка подключения: {str(e)}")
            return False
    
    def execute_query(self, query: str) -> Tuple[List[Dict[str, Any]], int]:
        """
        Выполнение SQL-запроса
        
        Args:
            query: SQL-запрос
            
        Returns:
            Tuple (результаты запроса, количество затронутых строк)
        """
        if not self.connection:
            raise Exception("Нет активного подключения. Сначала выполните connect()")
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            
            # Получаем результаты для SELECT запросов
            if query.strip().upper().startswith('SELECT'):
                results = cursor.fetchall()
                # Преобразуем результаты в список словарей
                if self.db_type == 'mysql':
                    results = list(results)
                elif self.db_type == 'postgresql':
                    columns = [desc[0] for desc in cursor.description]
                    results = [dict(zip(columns, row)) for row in results]
                elif self.db_type == 'mssql':
                    columns = [column[0] for column in cursor.description]
                    results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                
                row_count = len(results)
            else:
                # Для INSERT, UPDATE, DELETE запросов
                self.connection.commit()
                row_count = cursor.rowcount
                results = []
            
            cursor.close()
            return results, row_count
            
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Ошибка выполнения запроса: {str(e)}")
    
    def close(self):
        """Закрытие соединения"""
        if self.connection:
            self.connection.close()
            print("✓ Соединение закрыто")
    
    def format_results(self, results: List[Dict[str, Any]], max_rows: int = 20):
        """
        Форматирование результатов для вывода
        
        Args:
            results: Результаты запроса
            max_rows: Максимальное количество выводимых строк
        """
        if not results:
            print("Запрос не вернул данных")
            return
        
        total_rows = len(results)
        display_rows = results[:max_rows]
        
        # Получаем названия колонок
        columns = list(display_rows[0].keys())
        
        # Вычисляем ширину колонок
        col_widths = {}
        for col in columns:
            max_width = len(str(col))
            for row in display_rows:
                max_width = max(max_width, len(str(row.get(col, ''))))
            col_widths[col] = min(max_width, 50)  # Ограничиваем ширину
        
        # Выводим заголовок
        print("\n" + "="*sum(col_widths.values()) + "="*(len(columns)*3))
        header = " | ".join(col.ljust(col_widths[col]) for col in columns)
        print(header)
        print("-"*len(header))
        
        # Выводим строки
        for row in display_rows:
            line = " | ".join(str(row.get(col, '')).ljust(col_widths[col])[:col_widths[col]] 
                            for col in columns)
            print(line)
        
        print("="*sum(col_widths.values()) + "="*(len(columns)*3))
        
        if total_rows > max_rows:
            print(f"\nПоказано {max_rows} из {total_rows} строк")
        else:
            print(f"\nВсего строк: {total_rows}")

def main():
    print("="*50)
    print("SQL Query Executor - Удаленное выполнение запросов")
    print("="*50)
    
    # Выбор типа БД
    print("\nПоддерживаемые типы БД:")
    print("1. MySQL")
    print("2. PostgreSQL")
    print("3. Microsoft SQL Server")
    
    db_choice = input("\nВыберите тип БД (1-3): ").strip()
    
    db_types = {
        '1': 'mysql',
        '2': 'postgresql',
        '3': 'mssql'
    }
    
    if db_choice not in db_types:
        print("Неверный выбор. Завершение программы.")
        sys.exit(1)
    
    db_type = db_types[db_choice]
    
    # Ввод параметров подключения
    print("\n--- Параметры подключения ---")
    host = input("Хост (IP или домен): ").strip()
    username = input("Имя пользователя: ").strip()
    password = getpass.getpass("Пароль: ").strip()
    database = input("База данных (опционально, Enter для пропуска): ").strip() or None
    
    port_input = input("Порт (опционально, Enter для стандартного): ").strip()
    port = int(port_input) if port_input else None
    
    # Создание исполнителя
    executor = SQLQueryExecutor(db_type)
    
    # Подключение
    if not executor.connect(host, username, password, database, port):
        sys.exit(1)
    
    print("\n✓ Готов к выполнению запросов")
    print("Команды:")
    print("  - Введите SQL запрос для выполнения")
    print("  - 'exit' или 'quit' для выхода")
    print("  - 'help' для справки")
    print("-"*50)
    
    # Цикл выполнения запросов
    while True:
        try:
            print("\nSQL> ", end="")
            query = input().strip()
            
            if not query:
                continue
            
            if query.lower() in ['exit', 'quit']:
                break
            
            if query.lower() == 'help':
                print("\nСправка:")
                print("- Поддерживаются SELECT, INSERT, UPDATE, DELETE запросы")
                print("- Для SELECT запросов выводятся результаты в табличном виде")
                print("- Для модифицирующих запросов выводится количество затронутых строк")
                print("- Нажмите Ctrl+C для прерывания выполнения")
                continue
            
            # Выполнение запроса
            print("\nВыполнение запроса...")
            results, row_count = executor.execute_query(query)
            
            if results:
                print(f"\nРезультаты запроса (найдено строк: {row_count}):")
                executor.format_results(results)
            else:
                if row_count >= 0:
                    print(f"\n✓ Запрос выполнен успешно. Затронуто строк: {row_count}")
                else:
                    print("\n✓ Запрос выполнен успешно")
                    
        except KeyboardInterrupt:
            print("\n\nПрерывание выполнения...")
            continue
        except Exception as e:
            print(f"\n✗ Ошибка: {str(e)}")
    
    # Закрытие соединения
    executor.close()
    print("\nДо свидания!")
    
main()
