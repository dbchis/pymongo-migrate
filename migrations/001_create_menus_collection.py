"""Migration: create_menus_collection"""


def upgrade(db):
    """Tạo collection menus nếu chưa tồn tại"""
    if "menus" not in db.list_collection_names():
        db.create_collection("menus")
    print("Collection 'menus' created ")


def downgrade(db):
    """Xóa collection menus nếu muốn rollback"""
    if "menus" in db.list_collection_names():
        db.drop_collection("menus")
    print("Collection 'menus' dropped")
