import xml.etree.ElementTree as ET

# Step 6: same program, using XML
tree = ET.parse("books.xml")
root = tree.getroot()

# Load into a Python structure (list of dicts) so the search logic matches the JSON version
books = []
for book in root.findall("book"):
    books.append({
        "title": book.find("title").text,
        "author": book.find("author").text,
        "year": book.find("year").text,
    })

# Display the contents of the file
print("Books in books.xml:")
print("-" * 60)
for book in books:
    print(f"{book['title']} | {book['author']} | {book['year']}")
print("-" * 60)

while True:
    query = input("\nEnter a book title (or 'quit' to exit): ").strip()
    if query.lower() == "quit":
        print("Goodbye!")
        break

    found = None
    for book in books:
        if book["title"].lower() == query.lower():
            found = book
            break

    if found:
        print(f"Title:  {found['title']}")
        print(f"Author: {found['author']}")
        print(f"Year:   {found['year']}")
    else:
        print(f"'{query}' - title not found")
        