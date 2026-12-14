"""create marketplace schema

Revision ID: 2aa24d0e73f2
Revises: 
Create Date: 2026-12-14 11:38:22.779855
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '2aa24d0e73f2'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('categories',
    sa.Column('parent_id', sa.BigInteger(), nullable=True),
    sa.Column('slug', sa.String(length=255), nullable=False),
    sa.Column('name_ro', sa.String(length=255), nullable=False),
    sa.Column('name_ru', sa.String(length=255), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['parent_id'], ['categories.id'], name=op.f('categories_parent_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('categories_pkey')),
    sa.UniqueConstraint('slug', name=op.f('categories_slug_unique'))
    )
    op.create_table('listing_attributes',
    sa.Column('slug', sa.String(length=255), nullable=False),
    sa.Column('name_ro', sa.String(length=255), nullable=False),
    sa.Column('name_ru', sa.String(length=255), nullable=False),
    sa.Column('type', sa.Enum('select', 'number', 'text', 'boolean', name='listingattributetype', native_enum=False, length=20), nullable=False),
    sa.Column('unit', sa.String(length=20), nullable=True),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('listing_attributes_pkey')),
    sa.UniqueConstraint('slug', name=op.f('listing_attributes_slug_unique'))
    )
    op.create_table('locations',
    sa.Column('parent_id', sa.BigInteger(), nullable=True),
    sa.Column('slug', sa.String(length=255), nullable=False),
    sa.Column('name_ro', sa.String(length=255), nullable=False),
    sa.Column('name_ru', sa.String(length=255), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['parent_id'], ['locations.id'], name=op.f('locations_parent_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('locations_pkey')),
    sa.UniqueConstraint('slug', name=op.f('locations_slug_unique'))
    )
    op.create_table('users',
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('email_verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('phone', sa.String(length=20), nullable=True),
    sa.Column('phone_verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('avatar_path', sa.String(length=255), nullable=True),
    sa.Column('role', sa.Enum('user', 'moderator', 'admin', name='userrole', native_enum=False, length=20), server_default='user', nullable=False),
    sa.Column('locale', sa.String(length=2), server_default='ro', nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('users_pkey')),
    sa.UniqueConstraint('email', name=op.f('users_email_unique')),
    sa.UniqueConstraint('phone', name=op.f('users_phone_unique'))
    )
    op.create_table('access_tokens',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('access_tokens_user_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('access_tokens_pkey')),
    sa.UniqueConstraint('token_hash', name=op.f('access_tokens_token_hash_unique'))
    )
    op.create_index(op.f('access_tokens_user_id_index'), 'access_tokens', ['user_id'], unique=False)
    op.create_table('category_listing_attribute',
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_attribute_id', sa.BigInteger(), nullable=False),
    sa.Column('is_required', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('is_filterable', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['categories.id'], name=op.f('category_listing_attribute_category_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['listing_attribute_id'], ['listing_attributes.id'], name=op.f('category_listing_attribute_listing_attribute_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('category_listing_attribute_pkey')),
    sa.UniqueConstraint('category_id', 'listing_attribute_id', name=op.f('category_listing_attribute_category_id_listing_attribute_id_unique'))
    )
    op.create_table('listing_attribute_options',
    sa.Column('listing_attribute_id', sa.BigInteger(), nullable=False),
    sa.Column('value_ro', sa.String(length=255), nullable=False),
    sa.Column('value_ru', sa.String(length=255), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['listing_attribute_id'], ['listing_attributes.id'], name=op.f('listing_attribute_options_listing_attribute_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('listing_attribute_options_pkey'))
    )
    op.create_table('listings',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('location_id', sa.BigInteger(), nullable=False),
    sa.Column('offer_type', sa.Enum('sell', 'buy', 'rent_out', 'rent_in', 'exchange', 'give_away', name='offertype', native_enum=False, length=20), nullable=False),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('price', sa.BigInteger(), nullable=True),
    sa.Column('currency', sa.Enum('MDL', 'EUR', 'USD', name='currency', native_enum=False), nullable=True),
    sa.Column('price_type', sa.Enum('fixed', 'negotiable', 'free', name='pricetype', native_enum=False, length=20), nullable=False),
    sa.Column('status', sa.Enum('draft', 'moderation', 'active', 'rejected', 'expired', 'sold', name='listingstatus', native_enum=False, length=20), server_default='draft', nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('views_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['categories.id'], name=op.f('listings_category_id_foreign'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['location_id'], ['locations.id'], name=op.f('listings_location_id_foreign'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('listings_user_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('listings_pkey'))
    )
    op.create_index(op.f('listings_status_category_id_published_at_index'), 'listings', ['status', 'category_id', 'published_at'], unique=False)
    op.create_index(op.f('listings_status_location_id_index'), 'listings', ['status', 'location_id'], unique=False)
    op.create_table('conversations',
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('buyer_id', sa.BigInteger(), nullable=False),
    sa.Column('seller_id', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['buyer_id'], ['users.id'], name=op.f('conversations_buyer_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('conversations_listing_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['seller_id'], ['users.id'], name=op.f('conversations_seller_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('conversations_pkey')),
    sa.UniqueConstraint('listing_id', 'buyer_id', name=op.f('conversations_listing_id_buyer_id_unique'))
    )
    op.create_table('favorites',
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('favorites_listing_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('favorites_user_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('favorites_pkey')),
    sa.UniqueConstraint('user_id', 'listing_id', name=op.f('favorites_user_id_listing_id_unique'))
    )
    op.create_table('listing_attribute_values',
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_attribute_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_attribute_option_id', sa.BigInteger(), nullable=True),
    sa.Column('value_number', sa.Numeric(precision=15, scale=2), nullable=True),
    sa.Column('value_text', sa.String(length=255), nullable=True),
    sa.Column('value_boolean', sa.Boolean(), nullable=True),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['listing_attribute_id'], ['listing_attributes.id'], name=op.f('listing_attribute_values_listing_attribute_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['listing_attribute_option_id'], ['listing_attribute_options.id'], name=op.f('listing_attribute_values_listing_attribute_option_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('listing_attribute_values_listing_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('listing_attribute_values_pkey')),
    sa.UniqueConstraint('listing_id', 'listing_attribute_id', name=op.f('listing_attribute_values_listing_id_listing_attribute_id_unique'))
    )
    op.create_index(op.f('listing_attribute_values_listing_attribute_id_listing_attribute_option_id_index'), 'listing_attribute_values', ['listing_attribute_id', 'listing_attribute_option_id'], unique=False)
    op.create_index(op.f('listing_attribute_values_listing_attribute_id_value_number_index'), 'listing_attribute_values', ['listing_attribute_id', 'value_number'], unique=False)
    op.create_table('listing_images',
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('path', sa.String(length=255), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('listing_images_listing_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('listing_images_pkey'))
    )
    op.create_index(op.f('listing_images_listing_id_position_index'), 'listing_images', ['listing_id', 'position'], unique=False)
    op.create_table('messages',
    sa.Column('conversation_id', sa.BigInteger(), nullable=False),
    sa.Column('sender_id', sa.BigInteger(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], name=op.f('messages_conversation_id_foreign'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], name=op.f('messages_sender_id_foreign'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('messages_pkey'))
    )
    op.create_index(op.f('messages_conversation_id_created_at_index'), 'messages', ['conversation_id', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('messages_conversation_id_created_at_index'), table_name='messages')
    op.drop_table('messages')
    op.drop_index(op.f('listing_images_listing_id_position_index'), table_name='listing_images')
    op.drop_table('listing_images')
    op.drop_index(op.f('listing_attribute_values_listing_attribute_id_value_number_index'), table_name='listing_attribute_values')
    op.drop_index(op.f('listing_attribute_values_listing_attribute_id_listing_attribute_option_id_index'), table_name='listing_attribute_values')
    op.drop_table('listing_attribute_values')
    op.drop_table('favorites')
    op.drop_table('conversations')
    op.drop_index(op.f('listings_status_location_id_index'), table_name='listings')
    op.drop_index(op.f('listings_status_category_id_published_at_index'), table_name='listings')
    op.drop_table('listings')
    op.drop_table('listing_attribute_options')
    op.drop_table('category_listing_attribute')
    op.drop_index(op.f('access_tokens_user_id_index'), table_name='access_tokens')
    op.drop_table('access_tokens')
    op.drop_table('users')
    op.drop_table('locations')
    op.drop_table('listing_attributes')
    op.drop_table('categories')
