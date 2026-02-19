# HubSpotAPI 
A powerful command‑line interface for interacting with HubSpot CRM using:

- A custom query language  
- Batch import/export  
- JOINs via v4 associations  
- GraphQL queries  
- Object metadata inspection  
- Association creation  
- Pretty output formatting (table, JSON, CSV)  
- Personal Access Key authentication (no OAuth required)

This CLI is designed for **single‑user automation**, **data engineering**, and **developer workflows**, similar in spirit to Salesforce’s `sf.exe` but built specifically for HubSpot.

---

# Table of Contents
- [Features](#features)  
- [Installation](#installation)  
- [Authentication](#authentication)  
- [Folder Structure](#folder-structure)  
- [Query Language](#query-language)  
  - [SELECT](#select)  
  - [WHERE](#where)  
  - [ORDER BY](#order-by)  
  - [LIMIT](#limit)  
  - [COUNT](#count)  
  - [JOIN](#join)  
  - [GraphQL Mode](#graphql-mode)  
- [CLI Commands](#cli-commands)  
  - [Query](#query-command)  
  - [Export](#export-command)  
  - [Import](#import-command)  
  - [Describe](#describe-command)  
  - [Objects](#objects-command)  
  - [Associate](#associate-command)  
- [Output Formats](#output-formats)  
- [Extensibility](#extensibility)  

---

# ⭐ Features

### ✔ Custom Query Language  
A HubSpot‑native query syntax supporting:

- `SELECT`, `WHERE`, `ORDER BY`, `LIMIT`  
- `AND` / `OR` logic  
- `IN()` operator  
- `COUNT`  
- `JOIN` between objects  
- `SELECT *`  
- GraphQL mode  

### ✔ JOIN Support  
JOIN any two CRM objects using v4 associations:

```
FROM contacts
JOIN deals ON contact_to_deal
SELECT contacts.firstname, deals.amount
WHERE deals.amount > 10000
```

### ✔ Batch Import/Export  
Import or export any object or custom object to/from CSV.

### ✔ Object Metadata  
Describe any object:

```
hs describe contacts
```

### ✔ Object Listing  
List all CRM objects (standard + custom):

```
hs objects
```

### ✔ Association Creation  
Create associations between objects:

```
hs associate contacts 123 deals 456 contact_to_deal
```

### ✔ Pretty Output  
Choose between:

- `table` (default)  
- `json`  
- `csv`  

---

# ⭐ Installation

Clone your project:

```
git clone <your-repo>
cd hubspot_app
```

Install dependencies:

```
pip install -r requirements.txt
```

---

# ⭐ Authentication

This CLI uses **Personal Access Key** authentication — no OAuth, no browser, no refresh tokens.

Create a `.env` file (already `.gitignore`d):

```
YOUR_PERSONAL_ACCESS_KEY_HERE
```

The CLI loads this automatically via `config.py`.

---

# ⭐ Folder Structure

```
hubspot_app/
    client.py
    config.py

    command/
        batch.py
        query.py
        query_engine.py
        describe.py
        objects.py
        associations.py
        output.py
        util.py

    main.py
    README.md
```

---

# ⭐ Query Language

The query language is inspired by SQL/SOQL but designed specifically for HubSpot’s APIs.

### Basic Example

```
FROM contacts
SELECT firstname, lastname, email
WHERE email = 'justin@example.com'
ORDER BY createdate DESC
LIMIT 50
```

---

## SELECT

```
SELECT firstname, lastname
SELECT *
```

---

## WHERE

Supports:

- `=`
- `!=`
- `>`
- `>=`
- `<`
- `<=`
- `IN()`
- `AND`
- `OR`

Example:

```
WHERE lifecycle_stage = 'customer' AND createdate > 1700000000000
```

---

## ORDER BY

```
ORDER BY createdate DESC
ORDER BY amount ASC
```

---

## LIMIT

```
LIMIT 100
```

---

## COUNT

```
FROM contacts
COUNT
WHERE lifecycle_stage = 'customer'
```

Returns:

```
{"count": 12345}
```

---

## JOIN

JOIN two CRM objects via v4 associations:

```
FROM contacts
JOIN deals ON contact_to_deal
SELECT contacts.firstname, deals.amount
WHERE deals.amount > 10000
```

JOIN execution:

1. Query primary object via Search API  
2. Fetch associations via v4 batch read  
3. Batch read secondary objects  
4. Merge rows  
5. Apply SELECT logic  

---

## GraphQL Mode

Run raw GraphQL queries:

```
GRAPHQL {
  CRM {
    contact(uniqueIdentifier: "id", uniqueIdentifierValue: "123") {
      firstname
      lastname
      email
    }
  }
}
```

---

# ⭐ CLI Commands

All commands are executed via:

```
python main.py <command> [args] [--format table|json|csv]
```

---

## Query Command

```
python main.py query "
FROM contacts
SELECT firstname, lastname
WHERE email = 'test@example.com'
LIMIT 10
" --format table
```

---

## Export Command

```
python main.py export contacts contacts.csv
python main.py export 2-223255872 custom.csv
```

Exports all records to CSV.

---

## Import Command

```
python main.py import contacts contacts.csv
python main.py import 2-223255872 custom.csv
```

Automatically detects create vs update.

---

## Describe Command

```
python main.py describe contacts
```

Shows:

- property names  
- labels  
- types  
- field types  
- read-only flags  
- group names  

---

## Objects Command

```
python main.py objects
```

Lists all CRM objects.

---

## Associate Command

```
python main.py associate contacts 123 deals 456 contact_to_deal
```

Creates a single association.

---

# ⭐ Output Formats

Use `--format`:

```
--format table   (default)
--format json
--format csv
```

Example:

```
python main.py query "FROM deals LIMIT 5" --format json
```

---

# ⭐ Extensibility

This CLI is designed to be extended easily.  
You can add:

- Multiple JOINs  
- Nested filter groups  
- Query macros  
- Query caching  
- REPL mode (`hs shell`)  
- Plugin system  
- Batch delete  
- Batch association creation  
- Schema export/import  
