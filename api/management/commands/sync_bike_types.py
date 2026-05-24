import logging

from django.core.management.base import BaseCommand
from django.conf import settings

from api.integrations.nextbike.client import NextBikeClient
from api.models import BikeType as DjangoBikeType

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Fetch all bike types from the Nextbike API and upsert into the database."

    def handle(self, *args, **options):
        api_key = settings.NEXTBIKE_API_KEY
        client = NextBikeClient(api_key=api_key)

        self.stdout.write("Fetching bike types from Nextbike API…")
        api_bike_types = client.bike_types.get_all()
        self.stdout.write(f"  received {len(api_bike_types)} bike types")

        created_count = 0
        updated_count = 0

        # ------------------------------------------------------------------
        # Pass 1: create / update every BikeType *without* parent_type FK
        # ------------------------------------------------------------------
        for bt in api_bike_types:
            _, created = DjangoBikeType.objects.update_or_create(
                uid=bt.uid,
                defaults={
                    "name": bt.name,
                    "group_id": bt.biketype_group,
                    "form_factor_code": bt.formfactor_code or "",
                    "description": bt.description or "",
                    "info": bt.info or "",
                    "warning": bt.warning or "",
                    # parent_type resolved in pass 2
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        # ------------------------------------------------------------------
        # Pass 2: link parent_type FKs
        # ------------------------------------------------------------------
        linked_count = 0
        for bt in api_bike_types:
            if bt.parent_biketype_id and bt.parent_biketype_id != 0:
                try:
                    parent = DjangoBikeType.objects.get(uid=bt.parent_biketype_id)
                    DjangoBikeType.objects.filter(uid=bt.uid).update(parent_type=parent)
                    linked_count += 1
                except DjangoBikeType.DoesNotExist:
                    logger.warning(
                        f"Parent bike type uid={bt.parent_biketype_id} not found "
                        f"for bike type uid={bt.uid}"
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {created_count} created, {updated_count} updated, "
                f"{linked_count} parent links set."
            )
        )
