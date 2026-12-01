from abc import ABC, abstractmethod


class User(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def show_menu(self):
        pass


class Product:
    def __init__(self, name, price, quantity):
        self.name = name
        self.price = float(price)
        self.__quantity = int(quantity)

    @property
    def quantity(self):
        return self.__quantity

    def reduce_quantity(self, amount):
        if 0 < amount <= self.__quantity:
            self.__quantity -= amount
            return True
        return False

    def __str__(self):
        return f"{self.name} — {self.price:.2f} грн"


class Cart:
    def __init__(self):
        self.items = {}

    def add_product(self, product, amount):
        if amount <= 0:
            print("Кількість повинна бути більшою за нуль.")
            return
        current_amount = self.items.get(product.name, 0)
        if current_amount + amount > product.quantity:
            print("Недостатньо товару на складі.")
            return
        self.items[product.name] = current_amount + amount
        print("Товар додано до кошика.")

    def remove_product(self, product_name, amount):
        if product_name not in self.items:
            print("Такого товару немає в кошику.")
            return
        if amount <= 0:
            print("Кількість повинна бути більшою за нуль.")
            return
        if amount >= self.items[product_name]:
            del self.items[product_name]
        else:
            self.items[product_name] -= amount
        print("Кошик оновлено.")

    def show(self, catalog):
        if not self.items:
            print("Кошик порожній.")
            return
        total = 0.0
        print("\\n--- ВАШ КОШИК ---")
        for name, amount in self.items.items():
            product = catalog[name]
            subtotal = product.price * amount
            total += subtotal
            print(f"{name}: {amount} шт. × {product.price:.2f} грн = {subtotal:.2f} грн")
        print(f"Разом: {total:.2f} грн")

    def checkout(self, catalog):
        if not self.items:
            print("Кошик порожній.")
            return
        for name, amount in self.items.items():
            if catalog[name].quantity < amount:
                print(f"Недостатньо товару «{name}». Покупку скасовано.")
                return
        total = 0.0
        for name, amount in self.items.items():
            product = catalog[name]
            product.reduce_quantity(amount)
            total += product.price * amount
        self.items.clear()
        print(f"Покупку успішно здійснено! До сплати: {total:.2f} грн")


class Customer(User):
    def show_menu(self):
        print("\\n--- МЕНЮ ПОКУПЦЯ ---")
        print("1. Переглянути каталог")
        print("2. Додати товар у кошик")
        print("3. Видалити товар із кошика")
        print("4. Переглянути кошик")
        print("5. Купити товари")
        print("0. Вийти")


class Admin(User):
    def show_menu(self):
        print("\\n--- МЕНЮ АДМІНІСТРАТОРА ---")
        print("1. Переглянути залишки товарів")
        print("2. Переглянути каталог")
        print("0. Вийти")


class Shop:
    def __init__(self):
        self.catalog = {
            "Ноутбук": Product("Ноутбук", 25000, 5),
            "Смартфон": Product("Смартфон", 12000, 10),
            "Навушники": Product("Навушники", 1500, 15),
            "Мишка": Product("Мишка", 800, 20),
            "Клавіатура": Product("Клавіатура", 1800, 12),
        }
        self.cart = Cart()
        self.admin_login = "admin"
        self.admin_password = "1234"

    def show_catalog(self):
        print("\\n--- КАТАЛОГ ТОВАРІВ ---")
        products = sorted(self.catalog.values(), key=lambda product: product.price)
        for number, product in enumerate(products, start=1):
            print(f"{number}. {product} | Залишок: {product.quantity} шт.")

    def show_stock(self):
        print("\\n--- ЗАЛИШКИ НА СКЛАДІ ---")
        low_stock = list(filter(lambda product: product.quantity < 10, self.catalog.values()))
        for product in self.catalog.values():
            print(f"{product.name}: {product.quantity} шт.")
        if low_stock:
            print("\\nПотрібно поповнити запас:")
            for product in low_stock:
                print(f"- {product.name}: {product.quantity} шт.")

    def customer_menu(self):
        customer = Customer("Покупець")
        while True:
            customer.show_menu()
            choice = input("Ваш вибір: ").strip()
            if choice == "1":
                self.show_catalog()
            elif choice == "2":
                self.show_catalog()
                name = input("Введіть назву товару: ").strip()
                if name not in self.catalog:
                    print("Товар не знайдено.")
                    continue
                try:
                    amount = int(input("Введіть кількість: "))
                    self.cart.add_product(self.catalog[name], amount)
                except ValueError:
                    print("Введіть ціле число.")
            elif choice == "3":
                self.cart.show(self.catalog)
                name = input("Назва товару для видалення: ").strip()
                try:
                    amount = int(input("Кількість для видалення: "))
                    self.cart.remove_product(name, amount)
                except ValueError:
                    print("Введіть ціле число.")
            elif choice == "4":
                self.cart.show(self.catalog)
            elif choice == "5":
                self.cart.checkout(self.catalog)
            elif choice == "0":
                break
            else:
                print("Невірний пункт меню.")

    def admin_menu(self):
        login = input("Логін адміністратора: ").strip()
        password = input("Пароль адміністратора: ").strip()
        if login != self.admin_login or password != self.admin_password:
            print("Неправильний логін або пароль.")
            return
        admin = Admin("Адміністратор")
        while True:
            admin.show_menu()
            choice = input("Ваш вибір: ").strip()
            if choice == "1":
                self.show_stock()
            elif choice == "2":
                self.show_catalog()
            elif choice == "0":
                break
            else:
                print("Невірний пункт меню.")

    def run(self):
        while True:
            print("\\n========== МІНІМАГАЗИН ==========")
            print("1. Увійти як покупець")
            print("2. Увійти як адміністратор")
            print("0. Завершити роботу")
            choice = input("Ваш вибір: ").strip()
            if choice == "1":
                self.customer_menu()
            elif choice == "2":
                self.admin_menu()
            elif choice == "0":
                print("Дякуємо за відвідування магазину!")
                break
            else:
                print("Невірний пункт меню.")


if __name__ == "__main__":
    shop = Shop()
    shop.run()
