import pickle
from collections import UserDict
from datetime import datetime, timedelta
from typing import List, Callable


class Field:
    # Base class for record fields

    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    # Class for storing contact name

    pass


class Phone(Field):
    # Class for storing phone number with validation
    def __init__(self, value) -> None:
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)


class Birthday(Field):
    # Class for storing birthday
    def __init__(self, value):
        try:
            datetime_obj = datetime.strptime(value, "%d.%m.%Y")
            super().__init__(datetime_obj)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:
    # Class for storing contact information

    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def __str__(self):
        return f"Contact name: {self.name.value}, phones: {'; '.join(p.value for p in self.phones)}"

    def add_phone(self, phone_number) -> None:
        # Add phone to contact
        phone = Phone(phone_number)
        self.phones.append(phone)

    def remove_phone(self, phone_number) -> None:
        # Remove phone from contact
        self.phones = [phone for phone in self.phones if phone.value != phone_number]

    def edit_phone(self, old_phone_number, new_phone_number) -> None:
        # Edit phone in contact
        found = False
        for phone in self.phones:
            if phone.value == old_phone_number:
                # Validate new phone before changing
                new_phone = Phone(new_phone_number)
                phone.value = new_phone.value
                found = True
                break
        if not found:
            raise ValueError(f"Phone {old_phone_number} not found.")

    def find_phone(self, phone_number) -> Phone:
        # Find phone in contact
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday_str: str) -> None:
        # Add birthday to contact
        birthday = Birthday(birthday_str)
        self.birthday = birthday


class AddressBook(UserDict):
    # Class
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Record:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self) -> List[dict]:
        # list upcoming birthdays in the next week
        today = datetime.today().date()
        upcoming_birthdays = []

        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday_date = record.birthday.value.date()
            birthday_this_year = birthday_date.replace(year=today.year)

            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)

            days_until_birthday = (birthday_this_year - today).days

            if 0 <= days_until_birthday <= 7:
                celebration_date = birthday_this_year

                if celebration_date.weekday() in (5, 6):
                    days_to_monday = 7 - celebration_date.weekday()
                    celebration_date = celebration_date + timedelta(days=days_to_monday)

                upcoming_birthdays.append(
                    {
                        "name": record.name.value,
                        "congratulation_date": celebration_date.strftime("%d.%m.%Y"),
                    }
                )

        return upcoming_birthdays


def save_data(book: AddressBook, filename: str = "addressbook.pkl") -> None:
    # Save address book to file using pickle
    with open(filename, "wb") as f:
        pickle.dump(book, f)


def load_data(
    filename: str = "addressbook.pkl",
) -> AddressBook:
    # Load address book from file using pickle
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()  # Return a new address book if file not found


def input_error(func: Callable) -> Callable:
    # decorator for handling input errors
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Error: {str(e)}"
        except KeyError:
            return "Error: Contact not found."
        except IndexError:
            return (
                "Error: Invalid command format. Please provide all required arguments."
            )
        except Exception as e:
            return f"Error: {str(e)}"

    return inner


def parse_input(user_input: str):
    # Parse user input into command and arguments
    parts = user_input.strip().split()
    command = parts[0].lower() if parts else ""
    args = parts[1:] if len(parts) > 1 else []
    return command, args


@input_error
def add_contact(args, book: AddressBook):
    # Add new contact or add phone to existing one
    if len(args) < 2:
        raise IndexError("Please provide name and phone.")
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args, book: AddressBook):
    # Change phone number of a contact
    if len(args) < 3:
        raise IndexError("Please provide name, old phone, and new phone.")
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args, book: AddressBook):
    # Show phone numbers of a contact
    if len(args) < 1:
        raise IndexError("Please provide a name.")
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    if not record.phones:
        return f"{name} has no phone numbers."
    phones = "; ".join(phone.value for phone in record.phones)
    return f"{name}: {phones}"


@input_error
def show_all(args, book: AddressBook):
    # all contacts show
    if not book.data:
        return "Address book is empty."
    result = []
    for record in book.data.values():
        phones = "; ".join(phone.value for phone in record.phones)
        birthday_str = ""
        if record.birthday:
            birthday_str = f", birthday: {record.birthday.value.strftime('%d.%m.%Y')}"
        result.append(f"{record.name.value}: {phones}{birthday_str}")
    return "\n".join(result)


@input_error
def add_birthday(args, book: AddressBook):
    # Add birthday to a contact
    if len(args) < 2:
        raise IndexError("Please provide name and birthday (DD.MM.YYYY).")
    name, birthday, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    record.add_birthday(birthday)
    return f"Birthday added for {name}."


@input_error
def show_birthday(args, book: AddressBook):
    # Show birthday of a contact
    if len(args) < 1:
        raise IndexError("Please provide a name.")
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError(f"Contact {name} not found.")
    if record.birthday is None:
        return f"{name} has no birthday set."
    return f"{name}'s birthday: {record.birthday.value.strftime('%d.%m.%Y')}"


@input_error
def birthdays(args, book: AddressBook):  # Show upcoming birthdays
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next week."
    result = ["Upcoming birthdays:"]
    for item in upcoming:
        result.append(f"{item['name']}: {item['congratulation_date']}")
    return "\n".join(result)


def main():
    # loading data from file on startup
    book = load_data()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            # saving data to file before exiting
            save_data(book)
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(args, book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()
