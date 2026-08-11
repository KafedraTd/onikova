from enum import Enum


class Role(str, Enum):
    DIRECTOR = "director"
    ACCOUNTANT = "accountant"
    DECLARANT = "declarant"


ROLE_LABELS = {
    Role.DIRECTOR: "Директор",
    Role.ACCOUNTANT: "Бухгалтер",
    Role.DECLARANT: "Декларант",
}


class Section(str, Enum):
    COST = "cost"
    EXPENSES = "expenses"
    SALARY = "salary"
    VACATIONS = "vacations"
    PROFIT = "profit"
    CONTRACTS = "contracts"
    COUNTERPARTIES = "counterparties"
    EMPLOYEES = "employees"
    SERVICES = "services"
    USERS = "users"
    PERMISSIONS = "permissions"


SECTION_LABELS = {
    Section.COST: "Расчет стоимости",
    Section.EXPENSES: "Расходы",
    Section.SALARY: "Зарплата",
    Section.VACATIONS: "Отпуска",
    Section.PROFIT: "Прибыль",
    Section.CONTRACTS: "Договоры",
    Section.COUNTERPARTIES: "Контрагенты",
    Section.EMPLOYEES: "Сотрудники",
    Section.SERVICES: "Услуги",
    Section.USERS: "Пользователи",
    Section.PERMISSIONS: "Права",
}

NAV_SECTIONS = [
    Section.COST,
    Section.EXPENSES,
    Section.SALARY,
    Section.VACATIONS,
    Section.PROFIT,
]

DICT_SECTIONS = [
    Section.CONTRACTS,
    Section.COUNTERPARTIES,
    Section.EMPLOYEES,
    Section.SERVICES,
]

PAYMENT_STATUSES = ("Оплачен", "Не оплачен")

MONTH_NAMES_RU = {
    1: "Январь",
    2: "Февраль",
    3: "Март",
    4: "Апрель",
    5: "Май",
    6: "Июнь",
    7: "Июль",
    8: "Август",
    9: "Сентябрь",
    10: "Октябрь",
    11: "Ноябрь",
    12: "Декабрь",
}

# Default column/field keys per section (used for permissions UI)
CONTRACT_FIELDS = [
    "executor",
    "customer",
    "customer_inn",
    "customer_kpp",
    "contract_number",
    "contract_date",
    "scan_path",
    "rate_dt",
    "rate_extra",
    "broker_processing",
    "dt_expenses",
    "created_at",
    "updated_at",
]

CONTRACT_FIELD_LABELS = {
    "executor": "Исполнитель",
    "customer": "Заказчик",
    "customer_inn": "ИНН Заказчика",
    "customer_kpp": "КПП Заказчика",
    "contract_number": "Номер договора",
    "contract_date": "Дата договора",
    "scan_path": "Скан договора",
    "rate_dt": "Ставка за ДТ, руб",
    "rate_extra": "Ставка за доп.тов./конт. в ДТ, руб",
    "broker_processing": "Брокерское оформл.",
    "dt_expenses": "Расходы по ДТ",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

COUNTERPARTY_FIELDS = ["name", "inn", "kpp", "contacts", "note", "created_at", "updated_at"]
COUNTERPARTY_FIELD_LABELS = {
    "name": "Наименование",
    "inn": "ИНН",
    "kpp": "КПП",
    "contacts": "Контакты",
    "note": "Примечание",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

EMPLOYEE_FIELDS = ["full_name", "position", "contacts", "note", "created_at", "updated_at"]
EMPLOYEE_FIELD_LABELS = {
    "full_name": "ФИО",
    "position": "Должность",
    "contacts": "Контакты",
    "note": "Примечание",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

SERVICE_FIELDS = ["name", "price", "note", "created_at", "updated_at"]
SERVICE_FIELD_LABELS = {
    "name": "Наименование",
    "price": "Цена",
    "note": "Примечание",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

DECLARANT_COST_FIELDS = [
    "dt_number",
    "dt_issue_date",
    "customer",
    "goods_count",
    "customs_control",
    "client_manager",
    "declarant_name",
    "note",
    "created_at",
    "updated_at",
]

DECLARANT_COST_FIELD_LABELS = {
    "dt_number": "Номер ДТ",
    "dt_issue_date": "Дата выпуска ДТ",
    "customer": "Заказчик",
    "goods_count": "Товаров в ДТ",
    "customs_control": "ТК",
    "client_manager": "Менеджер клиента",
    "declarant_name": "Декларант",
    "note": "Примечание",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

ACCOUNTANT_COST_FIELDS = [
    "dt_number",
    "customer",
    "goods_count",
    "contract_number",
    "contract_date",
    "invoice_number",
    "act_number",
    "main_sheet_price",
    "extra_goods_qty",
    "extra_goods_price",
    "total_rub",
    "payment_status",
    "note",
    "tax_dt",
    "created_at",
    "updated_at",
]

ACCOUNTANT_COST_FIELD_LABELS = {
    "dt_number": "Номер ДТ",
    "customer": "Заказчик",
    "goods_count": "Товаров в ДТ",
    "contract_number": "Номер договора",
    "contract_date": "Дата договора",
    "invoice_number": "Номер счета",
    "act_number": "Номер акта",
    "main_sheet_price": "Осн.лист - Цена, руб",
    "extra_goods_qty": "Доп.товар - Кол-во",
    "extra_goods_price": "Доп.товар - Цена, руб",
    "total_rub": "Итого, руб",
    "payment_status": "Статус",
    "note": "Примечание",
    "tax_dt": "Налог за ДТ",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
}

SECTION_FIELDS = {
    Section.CONTRACTS: CONTRACT_FIELDS,
    Section.COUNTERPARTIES: COUNTERPARTY_FIELDS,
    Section.EMPLOYEES: EMPLOYEE_FIELDS,
    Section.SERVICES: SERVICE_FIELDS,
    Section.COST: DECLARANT_COST_FIELDS,
}

SECTION_FIELD_LABELS = {
    Section.CONTRACTS: CONTRACT_FIELD_LABELS,
    Section.COUNTERPARTIES: COUNTERPARTY_FIELD_LABELS,
    Section.EMPLOYEES: EMPLOYEE_FIELD_LABELS,
    Section.SERVICES: SERVICE_FIELD_LABELS,
    Section.COST: DECLARANT_COST_FIELD_LABELS,
}