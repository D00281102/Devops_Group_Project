
from fastapi import APIRouter, Depends, HTTPException, Query

from api.auth import get_current_user
from api.auth_db import get_auth_connection
from api.control_db import get_control_connection
from api.models import ControlSettings


control_router = APIRouter(tags=["control-settings"])


def check_building_access(building_id, user_id, admin_only=False):
    """Check that the user has permission to access the building."""
    with get_auth_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT role
                FROM building_members
                WHERE building_id = %s
                  AND user_id = %s
                  AND status = 'approved'
                """,
                (building_id, user_id),
            )
            membership = cur.fetchone()

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this building",
        )

    if admin_only and membership[0] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only building admins can update control settings",
        )


def format_control_settings(row):
    """Convert a database row into a control settings response."""
    return ControlSettings(
        temperature_threshold=row[0],
        humidity_threshold=row[1],
        light_enabled=row[2],
        updated_at=row[3].isoformat() if row[3] else None,
    )


@control_router.get(
    "/control-settings",
    response_model=ControlSettings,
)
def get_control_settings(
    building_id: int = Query(..., gt=0),
    current_user: dict = Depends(get_current_user),
):
    """Return control settings for an approved building member."""
    check_building_access(
        building_id,
        current_user["user_id"],
    )

    with get_control_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT temperature_threshold,
                       humidity_threshold,
                       light_enabled,
                       updated_at
                FROM control_settings
                WHERE building_id = %s
                """,
                (building_id,),
            )
            row = cur.fetchone()

            if row is None:
                cur.execute(
                    """
                    INSERT INTO control_settings (
                        building_id,
                        temperature_threshold,
                        humidity_threshold,
                        light_enabled
                    )
                    VALUES (%s, 25, 70, TRUE)
                    ON CONFLICT (building_id) DO NOTHING
                    """,
                    (building_id,),
                )

                cur.execute(
                    """
                    SELECT temperature_threshold,
                           humidity_threshold,
                           light_enabled,
                           updated_at
                    FROM control_settings
                    WHERE building_id = %s
                    """,
                    (building_id,),
                )
                row = cur.fetchone()

    return format_control_settings(row)


@control_router.put(
    "/control-settings",
    response_model=ControlSettings,
)
def update_control_settings(
    payload: ControlSettings,
    building_id: int = Query(..., gt=0),
    current_user: dict = Depends(get_current_user),
):
    """Allow approved building admins to update control settings."""
    check_building_access(
        building_id,
        current_user["user_id"],
        admin_only=True,
    )

    with get_control_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO control_settings (
                    building_id,
                    temperature_threshold,
                    humidity_threshold,
                    light_enabled,
                    updated_at
                )
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (building_id)
                DO UPDATE SET
                    temperature_threshold =
                        EXCLUDED.temperature_threshold,
                    humidity_threshold =
                        EXCLUDED.humidity_threshold,
                    light_enabled =
                        EXCLUDED.light_enabled,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING temperature_threshold,
                          humidity_threshold,
                          light_enabled,
                          updated_at
                """,
                (
                    building_id,
                    payload.temperature_threshold,
                    payload.humidity_threshold,
                    payload.light_enabled,
                ),
            )

            row = cur.fetchone()

    return format_control_settings(row)
