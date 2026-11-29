"""Load a realistic demo data set, built through the same model methods the app
uses, so the demo never shows a state real use couldn't produce."""

import datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountReport, InviteCode
from items.models import Item, Tag

DEMO_PASSWORD = "demo-pass-123"

STUDENTS = ["alex", "bella", "chris", "dana"]
FACULTY = ["prof_lee", "prof_kim"]

L = Item.Location
LOST, FOUND = Item.Type.LOST, Item.Type.FOUND

# Each entry: type, title, description, location, days ago, owner, tags, outcome.
# Outcomes:
#   ("pending",)                      waits in the review queue
#   ("open",)                         approved and public
#   ("claimed", claimant, note)       approved, then claimed
#   ("returned", claimant, note)      approved, claimed, then marked returned
#   ("reopened", claimant, note)      approved, claimed, then the claim rejected
#   ("rejected", moderator, reason)   rejected by a moderator (leaves a notice)
ITEMS = [
    (
        FOUND,
        "Black leather wallet",
        "Found under a table near the printers. Has a campus ID inside.",
        L.LIBRARY,
        1,
        "bella",
        ["Wallet"],
        (
            "claimed",
            "alex",
            "My ID says Alex Rivera and there's a $10 bill inside. Text 555-0101.",
        ),
    ),
    (
        LOST,
        "Silver MacBook Air",
        "13-inch, stickers of a cactus and a cat on the lid.",
        L.CLASSROOM_BUILDING,
        2,
        "alex",
        ["Electronics", "Bags"],
        (
            "claimed",
            "chris",
            "Found a MacBook with those stickers in room 204. Text 555-0105.",
        ),
    ),
    (
        FOUND,
        "Blue umbrella",
        "Compact umbrella left by the main entrance.",
        L.STUDENT_CENTER,
        3,
        "chris",
        ["Other"],
        ("open",),
    ),
    (
        FOUND,
        "Car keys with red lanyard",
        "Toyota key and two small keys on a red lanyard.",
        L.PARKING,
        1,
        "dana",
        ["Keys"],
        ("open",),
    ),
    (
        LOST,
        "Grey hoodie",
        "Campus logo hoodie, size M, left on the bleachers.",
        L.GYM,
        4,
        "bella",
        ["Clothing"],
        ("open",),
    ),
    (
        FOUND,
        "USB-C laptop charger",
        "65W charger still plugged in at a study table.",
        L.LIBRARY,
        2,
        "prof_lee",
        ["Electronics"],
        ("open",),
    ),
    (
        LOST,
        "Dorm room key",
        "Single brass key on a green ring.",
        L.DORMS,
        5,
        "chris",
        ["Keys"],
        ("open",),
    ),
    (
        FOUND,
        "Red water bottle",
        "Metal bottle with a mountain sticker.",
        L.CAFETERIA,
        6,
        "alex",
        ["Other"],
        ("open",),
    ),
    (
        FOUND,
        "Wireless earbuds case",
        "White earbuds case, no earbuds inside.",
        L.CAFETERIA,
        3,
        "bella",
        ["Electronics"],
        ("reopened", "dana", "Those are mine, I think. Message me."),
    ),
    (
        LOST,
        "Black backpack",
        "Black backpack with a calculus textbook and a blue notebook.",
        L.STUDENT_CENTER,
        7,
        "dana",
        ["Bags"],
        ("open",),
    ),
    (
        FOUND,
        "Prescription glasses",
        "Tortoiseshell frames in a brown case.",
        L.OTHER,
        2,
        "prof_kim",
        [],
        ("open",),
    ),
    (
        FOUND,
        "Student ID card",
        "ID card for a first-year student, found on the sidewalk.",
        L.PARKING,
        9,
        "chris",
        ["Wallet"],
        (
            "returned",
            "bella",
            "That's my ID, Bella Chen. I'm in the dorms, text 555-0102.",
        ),
    ),
    (
        LOST,
        "Calculator",
        "TI-84 with initials D.P. on the back.",
        L.CLASSROOM_BUILDING,
        12,
        "dana",
        ["Electronics"],
        (
            "returned",
            "prof_lee",
            "I found a TI-84 marked D.P. in my classroom. It's at my office, room 310.",
        ),
    ),
    (
        FOUND,
        "Gym bag",
        "Navy duffel with running shoes inside.",
        L.GYM,
        14,
        "prof_lee",
        ["Bags", "Clothing"],
        ("returned", "chris", "My duffel: the shoes are size 10 Nikes. Call 555-0103."),
    ),
    (
        FOUND,
        "Phone in a green case",
        "Android phone, locked, found on a bench.",
        L.DORMS,
        1,
        "alex",
        ["Electronics"],
        (
            "claimed",
            "dana",
            "Cracked corner on the case; the lock screen is a dog. 555-0104.",
        ),
    ),
    (
        LOST,
        "Scarf",
        "Long striped scarf, red and white.",
        L.LIBRARY,
        0,
        "bella",
        ["Clothing"],
        ("pending",),
    ),
    (
        FOUND,
        "Keychain with three keys",
        "Keys on a ring with a small flashlight.",
        L.STUDENT_CENTER,
        0,
        "chris",
        ["Keys"],
        ("pending",),
    ),
    (
        FOUND,
        "Textbook: Intro to Biology",
        "Hardcover, name written inside the cover.",
        L.CLASSROOM_BUILDING,
        1,
        "prof_kim",
        ["Other"],
        ("pending",),
    ),
    (
        LOST,
        "Free concert tickets!!!",
        "DM me for free tickets, totally legit.",
        L.OTHER,
        0,
        "alex",
        [],
        (
            "rejected",
            "prof_lee",
            "This isn't a lost or found item. Please only post real items.",
        ),
    ),
    (
        FOUND,
        "Lunch box",
        "Blue lunch box left on a cafeteria tray return.",
        L.CAFETERIA,
        8,
        "dana",
        ["Other"],
        ("open",),
    ),
]


class Command(BaseCommand):
    help = "Load demo users, items, claims and reports (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Refusing to load demo data with DEBUG off (demo accounts share "
                "a known password)."
            )
        User = get_user_model()
        if User.objects.filter(username__in=STUDENTS + FACULTY).exists():
            self.stdout.write("Demo data already loaded; nothing to do.")
            return
        admin = User.objects.filter(role=User.Role.ADMIN).first()
        if admin is None:
            raise CommandError(
                "No Admin account found. Run `manage.py createsuperuser` first."
            )

        with transaction.atomic():
            users = self._create_users(User)
            self._create_items(users)
            AccountReport.file(
                reporter=users["bella"],
                reported=users["alex"],
                reason="Posted a fake 'free tickets' listing to get people to DM.",
            )
            InviteCode.objects.create(created_by=admin)

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data loaded. Students: {', '.join(STUDENTS)}; "
                f"Faculty: {', '.join(FACULTY)}; password: {DEMO_PASSWORD}"
            )
        )

    def _create_users(self, User):
        users = {}
        for name in STUDENTS:
            users[name] = User.objects.create_user(name, password=DEMO_PASSWORD)
        for name in FACULTY:
            users[name] = User.objects.create_user(
                name, password=DEMO_PASSWORD, role=User.Role.FACULTY
            )
        return users

    def _create_items(self, users):
        tags = {tag.name: tag for tag in Tag.objects.all()}
        now = timezone.now()
        today = timezone.localdate()
        for index, row in enumerate(ITEMS):
            type_, title, description, location, days_ago, owner, tag_names = row[:7]
            outcome = row[7]
            owner = users[owner]
            item = Item.objects.create(
                type=type_,
                title=title,
                description=description,
                location=location,
                date=today - datetime.timedelta(days=days_ago),
                owner=owner,
            )
            item.tags.set([tags[name] for name in tag_names])
            # Spread posting times out so "Recently posted" sorting is visible.
            # (A timestamp, not a workflow state, so setting it directly is safe.)
            Item.objects.filter(pk=item.pk).update(
                created_at=now - datetime.timedelta(days=days_ago, hours=index)
            )
            self._apply_outcome(item, outcome, owner, users)

    def _apply_outcome(self, item, outcome, owner, users):
        kind = outcome[0]
        if kind == "pending":
            return
        # A moderator other than the poster reviews the post.
        moderator = (
            users["prof_kim"] if owner == users["prof_lee"] else users["prof_lee"]
        )
        if kind == "rejected":
            item.reject(users[outcome[1]], outcome[2])
            return
        item.approve(moderator)
        if kind == "open":
            return
        item.claim(users[outcome[1]], outcome[2])
        if kind == "returned":
            item.mark_returned(owner)
        elif kind == "reopened":
            item.reject_claim(owner)
