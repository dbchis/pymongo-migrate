import os
import sys
import importlib
import argparse
import datetime
from pymongo import MongoClient

# --- CẤU HÌNH ---
MONGO_URI = "mongodb://mongo:27017/tripc_db"
MIGRATION_DIR = "migrations"

# Đảm bảo python có thể import từ folder hiện tại
sys.path.append(os.getcwd())


def get_db():
    client = MongoClient(MONGO_URI)
    return client.get_default_database()


def get_migration_files():
    """Lấy danh sách file migration và sắp xếp theo version."""
    if not os.path.exists(MIGRATION_DIR):
        return []
    files = [f for f in os.listdir(MIGRATION_DIR) if f.endswith(
        ".py") and f[0:3].isdigit()]
    # Sắp xếp theo số thứ tự đầu file (001, 002...)
    files.sort(key=lambda x: int(x.split("_")[0]))
    return files


def get_applied_versions(db):
    """Lấy danh sách các version đã được apply vào DB."""
    return {m["version"] for m in db.migrations.find()}


def cmd_version(db):
    """Hiển thị version hiện tại (lớn nhất)."""
    applied = get_applied_versions(db)
    current = max([int(v) for v in applied], default=0)
    print(f"Current version: {current}")


def cmd_up(db, steps=None):
    """Chạy migration UP."""
    files = get_migration_files()
    applied = get_applied_versions(db)

    count = 0
    for file in files:
        version_str = file.split("_")[0]

        if version_str in applied:
            continue  # Đã chạy rồi thì bỏ qua

        # Nếu có giới hạn steps và đã chạy đủ
        if steps is not None and count >= steps:
            break

        # Thực hiện Apply
        print(f"Applying: {file} ...")
        try:
            module_name = f"{MIGRATION_DIR}.{file[:-3]}"
            module = importlib.import_module(module_name)

            if hasattr(module, 'upgrade'):
                module.upgrade(db)

                # Lưu log vào DB
                db.migrations.insert_one({
                    "version": version_str,
                    "name": file,
                    "applied_at": datetime.datetime.now()
                })
                print(f"-> OK")
                count += 1
            else:
                print(f"-> SKIPPED (No upgrade function found in {file})")

        except Exception as e:
            print(f"-> FAILED: {e}")
            sys.exit(1)  # Dừng ngay lập tức nếu lỗi

    if count == 0:
        print("No changes applied.")
    else:
        print(f"Applied {count} migrations.")


def cmd_down(db, steps=1):
    """Chạy migration DOWN (Mặc định lùi 1 bước)."""
    # Lấy file và đảo ngược danh sách để đi từ mới nhất về cũ nhất
    files = get_migration_files()
    files.reverse()

    applied = get_applied_versions(db)

    count = 0
    for file in files:
        version_str = file.split("_")[0]

        # Chỉ down những cái ĐÃ apply
        if version_str not in applied:
            continue

        if steps is not None and count >= steps:
            break

        print(f"Reverting: {file} ...")
        try:
            module_name = f"{MIGRATION_DIR}.{file[:-3]}"
            module = importlib.import_module(module_name)

            if hasattr(module, 'downgrade'):
                module.downgrade(db)

                # Xóa log khỏi DB
                db.migrations.delete_one({"version": version_str})
                print(f"-> OK")
                count += 1
            else:
                print(f"-> SKIPPED (No downgrade function found in {file})")

        except Exception as e:
            print(f"-> FAILED: {e}")
            sys.exit(1)

    if count == 0:
        print("No changes reverted.")
    else:
        print(f"Reverted {count} migrations.")


def cmd_force(db, version):
    """
    Ép trạng thái DB về version chỉ định mà KHÔNG chạy code upgrade/downgrade.
    Dùng để sửa lỗi khi DB record bị lệch với code thực tế.
    """
    target_v = int(version)
    print(f"Forcing version to {target_v}...")

    files = get_migration_files()

    # Xóa sạch các record > version mục tiêu
    # (Giả sử ta đang rollback bằng tay nhưng quên xóa record)
    db.migrations.delete_many({"version": {"$gt": f"{target_v:03d}"}})

    # Insert các record còn thiếu <= version mục tiêu
    # (Giả sử ta đã chạy tay code SQL/Mongo shell rồi nhưng chưa có record)
    applied = get_applied_versions(db)

    for file in files:
        v_str = file.split("_")[0]
        v_int = int(v_str)

        if v_int <= target_v and v_str not in applied:
            print(f"Marking {v_str} as applied (dirty write)")
            db.migrations.insert_one({
                "version": v_str,
                "name": file,
                "applied_at": datetime.datetime.now(),
                "forced": True
            })

    print("Force complete.")


def main():
    parser = argparse.ArgumentParser(description="MongoDB Migration Tool")
    subparsers = parser.add_subparsers(
        dest="command", help="Available commands")

    # Command: up
    parser_up = subparsers.add_parser("up", help="Apply pending migrations")
    parser_up.add_argument("steps", nargs="?", type=int, default=None,
                           help="Number of migrations to apply (default: all)")

    # Command: down
    parser_down = subparsers.add_parser("down", help="Rollback migrations")
    parser_down.add_argument("steps", nargs="?", type=int, default=1,
                             help="Number of migrations to rollback (default: 1)")

    # Command: version
    subparsers.add_parser("version", help="Show current migration version")

    # Command: force
    parser_force = subparsers.add_parser(
        "force", help="Force set version (no execution)")
    parser_force.add_argument(
        "version", type=int, help="Target version number")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    db = get_db()

    if args.command == "up":
        cmd_up(db, args.steps)
    elif args.command == "down":
        cmd_down(db, args.steps)
    elif args.command == "version":
        cmd_version(db)
    elif args.command == "force":
        cmd_force(db, args.version)


if __name__ == "__main__":
    main()
