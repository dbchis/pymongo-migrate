"""Migration: create_reviews_collection"""


def upgrade(db):
    """Tạo collection reivews nếu chưa tồn tại"""
    if "reviews" not in db.list_collection_names():
        db.create_collection("reviews")
    print("Collection 'reivews' created ")


def downgrade(db):
    """Xóa collection reviews nếu muốn rollback"""
    if "reviews" in db.list_collection_names():
        db.drop_collection("reviews")
    print("Collection 'reviews' dropped")
