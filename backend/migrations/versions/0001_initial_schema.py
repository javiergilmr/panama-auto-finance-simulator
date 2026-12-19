"""initial schema

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Budget references from the project brief. They are NOT insurance quotes.
VEHICLE_TYPES = [
    ("hatchback", "Hatchback", 500),
    ("sedan", "Sedán", 538),
    ("suv", "SUV", 570),
    ("pickup", "Pickup", 700),
    ("mpv", "MPV", 570),
]


def upgrade() -> None:
    op.create_table(
        "dim_brand",
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("brand_id", name=op.f("pk_dim_brand")),
        sa.UniqueConstraint("name", name=op.f("uq_dim_brand_name")),
    )
    op.create_table(
        "dim_dealership",
        sa.Column("dealership_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.PrimaryKeyConstraint("dealership_id", name=op.f("pk_dim_dealership")),
        sa.UniqueConstraint("name", name=op.f("uq_dim_dealership_name")),
    )
    op.create_table(
        "dim_vehicle_type",
        sa.Column("vehicle_type_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.PrimaryKeyConstraint("vehicle_type_id", name=op.f("pk_dim_vehicle_type")),
        sa.UniqueConstraint("code", name=op.f("uq_dim_vehicle_type_code")),
    )
    op.create_table(
        "etl_execution_logs",
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("trigger", sa.String(length=20), nullable=False),
        sa.Column("data_source", sa.String(length=20), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expected_count", sa.Integer(), nullable=True),
        sa.Column("extracted_count", sa.Integer(), nullable=False),
        sa.Column("loaded_count", sa.Integer(), nullable=False),
        sa.Column("rejected_count", sa.Integer(), nullable=False),
        sa.Column("new_count", sa.Integer(), nullable=False),
        sa.Column("price_change_count", sa.Integer(), nullable=False),
        sa.Column("deactivated_count", sa.Integer(), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "data_source IN ('bgeneral','synthetic')",
            name=op.f("ck_etl_execution_logs_data_source"),
        ),
        sa.CheckConstraint(
            "status IN ('RUNNING','SUCCESS','PARTIAL','FAILED')",
            name=op.f("ck_etl_execution_logs_status"),
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_etl_execution_logs")),
    )
    op.create_index(
        op.f("ix_etl_execution_logs_started_at"), "etl_execution_logs", ["started_at"], unique=False
    )
    op.create_index(
        op.f("ix_etl_execution_logs_status"), "etl_execution_logs", ["status"], unique=False
    )
    op.create_table(
        "dim_vehicle",
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("source_slug", sa.String(length=200), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("vehicle_type_id", sa.Integer(), nullable=True),
        sa.Column("dealership_id", sa.Integer(), nullable=True),
        sa.Column("model", sa.String(length=160), nullable=False),
        sa.Column("version", sa.String(length=160), nullable=True),
        sa.Column("source_type_label", sa.String(length=60), nullable=True),
        sa.Column("price_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("fuel_type", sa.String(length=40), nullable=True),
        sa.Column("transmission", sa.String(length=60), nullable=True),
        sa.Column("passengers", sa.Integer(), nullable=True),
        sa.Column("doors", sa.Integer(), nullable=True),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("availability", sa.String(length=60), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("detail_extracted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.CheckConstraint(
            "doors IS NULL OR doors BETWEEN 1 AND 10", name=op.f("ck_dim_vehicle_doors")
        ),
        sa.CheckConstraint(
            "passengers IS NULL OR passengers BETWEEN 1 AND 60",
            name=op.f("ck_dim_vehicle_passengers"),
        ),
        sa.CheckConstraint("price_usd > 0", name=op.f("ck_dim_vehicle_price_positive")),
        sa.ForeignKeyConstraint(
            ["brand_id"], ["dim_brand.brand_id"], name=op.f("fk_dim_vehicle_brand_id")
        ),
        sa.ForeignKeyConstraint(
            ["dealership_id"],
            ["dim_dealership.dealership_id"],
            name=op.f("fk_dim_vehicle_dealership_id"),
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_type_id"],
            ["dim_vehicle_type.vehicle_type_id"],
            name=op.f("fk_dim_vehicle_vehicle_type_id"),
        ),
        sa.PrimaryKeyConstraint("vehicle_id", name=op.f("pk_dim_vehicle")),
        sa.UniqueConstraint("source_slug", name=op.f("uq_dim_vehicle_source_slug")),
    )
    op.create_index(
        "ix_dim_vehicle_active_price", "dim_vehicle", ["is_active", "price_usd"], unique=False
    )
    op.create_index(op.f("ix_dim_vehicle_brand_id"), "dim_vehicle", ["brand_id"], unique=False)
    op.create_index(
        op.f("ix_dim_vehicle_dealership_id"), "dim_vehicle", ["dealership_id"], unique=False
    )
    op.create_index(
        op.f("ix_dim_vehicle_vehicle_type_id"), "dim_vehicle", ["vehicle_type_id"], unique=False
    )
    op.create_table(
        "etl_data_quality_errors",
        sa.Column("error_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("source_slug", sa.String(length=200), nullable=True),
        sa.Column("rule", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=10), nullable=False),
        sa.Column("field", sa.String(length=60), nullable=True),
        sa.Column("raw_value", sa.String(length=300), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "severity IN ('WARNING','ERROR')", name=op.f("ck_etl_data_quality_errors_severity")
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["etl_execution_logs.run_id"],
            name=op.f("fk_etl_data_quality_errors_run_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("error_id", name=op.f("pk_etl_data_quality_errors")),
    )
    op.create_index(
        op.f("ix_etl_data_quality_errors_run_id"),
        "etl_data_quality_errors",
        ["run_id"],
        unique=False,
    )
    op.create_table(
        "insurance_rates",
        sa.Column("insurance_rate_id", sa.Integer(), nullable=False),
        sa.Column("vehicle_type_id", sa.Integer(), nullable=False),
        sa.Column("annual_premium_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "annual_premium_usd >= 0", name=op.f("ck_insurance_rates_premium_not_negative")
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_type_id"],
            ["dim_vehicle_type.vehicle_type_id"],
            name=op.f("fk_insurance_rates_vehicle_type_id"),
        ),
        sa.PrimaryKeyConstraint("insurance_rate_id", name=op.f("pk_insurance_rates")),
        sa.UniqueConstraint("vehicle_type_id", name=op.f("uq_insurance_rates_vehicle_type_id")),
    )
    op.create_table(
        "fact_vehicle_price_history",
        sa.Column("price_history_id", sa.Integer(), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=True),
        sa.Column("price_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("previous_price_usd", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "price_usd > 0", name=op.f("ck_fact_vehicle_price_history_price_positive")
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["etl_execution_logs.run_id"],
            name=op.f("fk_fact_vehicle_price_history_run_id"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["dim_vehicle.vehicle_id"],
            name=op.f("fk_fact_vehicle_price_history_vehicle_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("price_history_id", name=op.f("pk_fact_vehicle_price_history")),
        sa.UniqueConstraint(
            "vehicle_id",
            "observed_at",
            name=op.f("uq_fact_vehicle_price_history_vehicle_id_observed_at"),
        ),
    )
    op.create_index(
        "ix_fact_vehicle_price_history_observed_at",
        "fact_vehicle_price_history",
        ["observed_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_fact_vehicle_price_history_run_id"),
        "fact_vehicle_price_history",
        ["run_id"],
        unique=False,
    )
    op.create_table(
        "financing_scenarios",
        sa.Column("scenario_id", sa.Uuid(), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=True),
        sa.Column("price_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("down_payment_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("annual_rate_pct", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("term_months", sa.Integer(), nullable=False),
        sa.Column("monthly_budget_usd", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("monthly_payment_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_interest_usd", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("vehicle_type_code", sa.String(length=30), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "annual_rate_pct BETWEEN 0 AND 100", name=op.f("ck_financing_scenarios_rate_range")
        ),
        sa.CheckConstraint(
            "down_payment_usd BETWEEN 0 AND price_usd",
            name=op.f("ck_financing_scenarios_down_payment_range"),
        ),
        sa.CheckConstraint("price_usd > 0", name=op.f("ck_financing_scenarios_price_positive")),
        sa.CheckConstraint(
            "term_months BETWEEN 12 AND 96", name=op.f("ck_financing_scenarios_term_range")
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["dim_vehicle.vehicle_id"],
            name=op.f("fk_financing_scenarios_vehicle_id"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("scenario_id", name=op.f("pk_financing_scenarios")),
    )
    op.create_index(
        op.f("ix_financing_scenarios_created_at"),
        "financing_scenarios",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_financing_scenarios_vehicle_id"),
        "financing_scenarios",
        ["vehicle_id"],
        unique=False,
    )

    types = sa.table(
        "dim_vehicle_type",
        sa.column("vehicle_type_id", sa.Integer),
        sa.column("code", sa.String),
        sa.column("name", sa.String),
    )
    rates = sa.table(
        "insurance_rates",
        sa.column("vehicle_type_id", sa.Integer),
        sa.column("annual_premium_usd", sa.Numeric(12, 2)),
    )
    op.bulk_insert(types, [{"code": c, "name": n} for c, n, _ in VEHICLE_TYPES])
    for code, _, premium in VEHICLE_TYPES:
        op.execute(
            rates.insert().from_select(
                ["vehicle_type_id", "annual_premium_usd"],
                sa.select(types.c.vehicle_type_id, sa.literal(premium)).where(types.c.code == code),
            )
        )


def downgrade() -> None:
    op.drop_index(op.f("ix_financing_scenarios_vehicle_id"), table_name="financing_scenarios")
    op.drop_index(op.f("ix_financing_scenarios_created_at"), table_name="financing_scenarios")
    op.drop_table("financing_scenarios")
    op.drop_index(
        op.f("ix_fact_vehicle_price_history_run_id"), table_name="fact_vehicle_price_history"
    )
    op.drop_index(
        "ix_fact_vehicle_price_history_observed_at", table_name="fact_vehicle_price_history"
    )
    op.drop_table("fact_vehicle_price_history")
    op.drop_table("insurance_rates")
    op.drop_index(op.f("ix_etl_data_quality_errors_run_id"), table_name="etl_data_quality_errors")
    op.drop_table("etl_data_quality_errors")
    op.drop_index(op.f("ix_dim_vehicle_vehicle_type_id"), table_name="dim_vehicle")
    op.drop_index(op.f("ix_dim_vehicle_dealership_id"), table_name="dim_vehicle")
    op.drop_index(op.f("ix_dim_vehicle_brand_id"), table_name="dim_vehicle")
    op.drop_index("ix_dim_vehicle_active_price", table_name="dim_vehicle")
    op.drop_table("dim_vehicle")
    op.drop_index(op.f("ix_etl_execution_logs_status"), table_name="etl_execution_logs")
    op.drop_index(op.f("ix_etl_execution_logs_started_at"), table_name="etl_execution_logs")
    op.drop_table("etl_execution_logs")
    op.drop_table("dim_vehicle_type")
    op.drop_table("dim_dealership")
    op.drop_table("dim_brand")
