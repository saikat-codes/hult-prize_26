import json
import logging
import threading

import gspread
from django.conf import settings
from google.oauth2.service_account import Credentials

from .models import Team, TeamMember

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
_sync_lock = threading.Lock()


def _build_rows():
    """Build spreadsheet rows for formed teams and ungrouped registered users."""
    rows = [
        ['Team Name', 'Member Name', 'Role', 'Email', 'Phone No.', 'Verified']
    ]

    for team in Team.objects.select_related('user').all():
        members = list(TeamMember.objects.filter(team=team))
        has_members = any(m.email for m in members)
        if team.team_name or has_members:
            leader_name = (
                f'{team.user.first_name} {team.user.last_name}'.strip()
                or team.user.username
            )
            rows.append([
                team.team_name or '(Unnamed Team)',
                leader_name,
                'Leader',
                team.user.email,
                team.leader_phone_no,
                'Yes' if team.is_verified else 'No',
            ])
            for m in members:
                if not m.email:
                    continue
                rows.append([
                    team.team_name or '(Unnamed Team)',
                    f'{m.first_name} {m.last_name}'.strip(),
                    'Member',
                    m.email,
                    m.phone_no,
                    'Yes',
                ])
            rows.append([])

    rows.append([])
    rows.append(['Registered (Not in a Team)'])
    rows.append(['Name', 'Email', 'Phone No.', 'Verified'])

    for team in Team.objects.select_related('user').all():
        has_members = TeamMember.objects.filter(team=team).exclude(email='').exists()
        in_other_team = TeamMember.objects.filter(email=team.user.email).exists()
        if not team.team_name and not has_members and not in_other_team:
            name = (
                f'{team.user.first_name} {team.user.last_name}'.strip()
                or team.user.username
            )
            rows.append([
                name,
                team.user.email,
                team.leader_phone_no,
                'Yes' if team.is_verified else 'No',
            ])

    return rows


def sync_teams_to_sheet(return_error=False):
    """Sync all teams and registered users to the configured Google Sheet."""
    creds_raw = (getattr(settings, 'GOOGLE_SHEETS_CREDENTIALS_JSON', '') or '').strip()
    sheet_id = (getattr(settings, 'GOOGLE_SHEET_ID', '') or '').strip()
    if not creds_raw or not sheet_id:
        missing = []
        if not creds_raw:
            missing.append('GOOGLE_SHEETS_CREDENTIALS_JSON')
        if not sheet_id:
            missing.append('GOOGLE_SHEET_ID')
        msg = f'Missing env var(s): {", ".join(missing)}'
        return (False, msg) if return_error else False

    try:
        with _sync_lock:
            creds_info = json.loads(creds_raw, strict=False)
            credentials = Credentials.from_service_account_info(creds_info, scopes=SCOPES)
            client = gspread.authorize(credentials)
            worksheet = client.open_by_key(sheet_id).sheet1
            rows = _build_rows()
            worksheet.clear()
            worksheet.update(values=rows, range_name='A1', value_input_option='USER_ENTERED')
        return (True, None) if return_error else True
    except Exception as exc:
        logger.warning('Google Sheets sync failed: %s', exc)
        return (False, str(exc)) if return_error else False


def sync_teams_async():
    """Run Google Sheets sync in a background daemon thread."""
    if not getattr(settings, 'GOOGLE_SHEETS_CREDENTIALS_JSON', '') or not getattr(
        settings, 'GOOGLE_SHEET_ID', ''
    ):
        return
    threading.Thread(target=sync_teams_to_sheet, daemon=True).start()
