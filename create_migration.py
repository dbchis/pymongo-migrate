import os
from datetime import datetime

MIGRATIONS_DIR = "migrations"

TEMPLATE = """\"\"\"Migration: {name}\"\"\"

def upgrade(db):
    \"\"\"Write your upgrade logic here\"\"\"
    pass

def downgrade(db):
    \"\"\"Write your downgrade logic here\"\"\"
    pass
"""


def get_next_version():
    """Tìm file migration lớn nhất và +1"""
    files = os.listdir(MIGRATIONS_DIR)
    versions = []
    for f in files:
        if f.endswith(".py") and f[0:3].isdigit():
            versions.append(int(f[0:3]))
    return max(versions, default=0) + 1


def create_migration_file(name):
    if not os.path.exists(MIGRATIONS_DIR):
        os.makedirs(MIGRATIONS_DIR)

    version = get_next_version()
    filename = f"{version:03d}_{name}.py"
    filepath = os.path.join(MIGRATIONS_DIR, filename)

    with open(filepath, "w") as f:
        f.write(TEMPLATE.format(name=name))

    print(f"Migration file created: {filepath}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python create_migration.py <migration_name>")
        sys.exit(1)

    migration_name = sys.argv[1].replace(" ", "_").lower()
    create_migration_file(migration_name)
