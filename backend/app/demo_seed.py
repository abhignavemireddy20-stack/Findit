from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from .config import UPLOAD_DIR
from .models import (
    AIAnalysis,
    AgentExecutionLog,
    FoundItem,
    LostItem,
    Notification,
    PotentialMatch,
    RecoveryRecord,
    User,
    VerificationQuestion,
    VerificationResponse,
)
from .orchestrator import AgentOrchestrator
from .security import hash_password


def _generate_demo_image(filename: str, kind: str, variant: int = 0) -> str:
    """Create crisp, realistic stylized item images for visual similarity & demo display."""
    dest = UPLOAD_DIR / "demo" / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    w, h = 480, 360

    bg_colors = {
        0: (241, 245, 249),  # cool slate studio
        1: (236, 242, 248),  # slightly warmer indoor table
    }
    img = Image.new("RGB", (w, h), bg_colors.get(variant, (241, 245, 249)))
    d = ImageDraw.Draw(img)

    # Subtle desk surface
    d.rectangle([0, 260, w, h], fill=(226, 232, 240) if variant == 0 else (218, 226, 236))

    if kind == "laptop_bag":
        # Black sleek laptop bag
        offset = 8 if variant == 1 else 0
        d.rounded_rectangle([110 + offset, 95, 370 + offset, 280], radius=18, fill=(24, 26, 32), outline=(55, 65, 81), width=4)
        # Handle
        d.arc([195 + offset, 58, 285 + offset, 120], start=180, end=360, fill=(35, 38, 46), width=10)
        # Front pocket & silver zipper
        d.rounded_rectangle([130 + offset, 165, 350 + offset, 260], radius=10, fill=(33, 37, 45), outline=(75, 85, 99), width=2)
        d.line([135 + offset, 175, 345 + offset, 175], fill=(165, 175, 190), width=4)
        # Small red tag accent
        d.rectangle([332 + offset, 170, 346 + offset, 186], fill=(220, 38, 38))

    elif kind == "earbuds":
        # White wireless earbuds charging case
        d.rounded_rectangle([165, 110, 315, 255], radius=38, fill=(250, 250, 252), outline=(203, 213, 225), width=4)
        d.line([168, 162, 312, 162], fill=(180, 190, 205), width=3)
        d.ellipse([235, 180, 245, 190], fill=(34, 197, 94))
        # Subtle blue silicone sleeve accent if variant 1
        if variant == 1:
            d.rounded_rectangle([165, 165, 315, 255], radius=30, fill=(245, 247, 250), outline=(148, 163, 184), width=3)

    elif kind == "wallet":
        # Brown leather bifold wallet
        d.rounded_rectangle([130, 120, 350, 260], radius=14, fill=(120, 68, 36), outline=(85, 45, 20), width=4)
        d.line([145, 134, 335, 134], fill=(165, 105, 65), width=2)
        d.line([145, 246, 335, 246], fill=(165, 105, 65), width=2)
        d.rectangle([280, 175, 348, 205], fill=(102, 56, 28), outline=(72, 38, 18), width=2)

    elif kind == "passport":
        # Navy blue passport booklet
        d.rounded_rectangle([165, 80, 315, 285], radius=10, fill=(28, 52, 99), outline=(18, 35, 70), width=4)
        d.ellipse([212, 145, 268, 201], outline=(218, 178, 82), width=3)
        d.line([240, 145, 240, 201], fill=(218, 178, 82), width=2)
        d.line([212, 173, 268, 173], fill=(218, 178, 82), width=2)
        d.rectangle([195, 110, 285, 124], fill=(218, 178, 82))

    elif kind == "watch":
        # Silver & navy smartwatch
        d.rectangle([215, 65, 265, 295], fill=(30, 58, 138))
        d.rounded_rectangle([192, 125, 288, 235], radius=22, fill=(148, 163, 184), outline=(100, 116, 139), width=4)
        d.rounded_rectangle([202, 135, 278, 225], radius=16, fill=(15, 23, 42))
        d.arc([215, 150, 265, 200], start=0, end=270, fill=(20, 184, 166), width=5)

    elif kind == "ring":
        # Gold ring
        d.ellipse([175, 115, 305, 245], outline=(217, 167, 45), width=18)
        d.ellipse([193, 133, 287, 227], outline=(245, 208, 92), width=4)

    elif kind == "glasses":
        # Black tortoiseshell eyeglasses
        d.rounded_rectangle([115, 145, 220, 215], radius=18, fill=(219, 234, 254), outline=(30, 30, 36), width=8)
        d.rounded_rectangle([260, 145, 365, 215], radius=18, fill=(219, 234, 254), outline=(30, 30, 36), width=8)
        d.line([220, 172, 260, 172], fill=(30, 30, 36), width=7)

    img.save(dest, format="PNG")
    return f"/uploads/demo/{filename}"


async def seed_demo_data(db: Session, force_reset: bool = False) -> dict:
    if force_reset:
        # Clear tables in FK-safe order
        db.query(AgentExecutionLog).delete()
        db.query(Notification).delete()
        db.query(RecoveryRecord).delete()
        db.query(VerificationResponse).delete()
        db.query(VerificationQuestion).delete()
        db.query(PotentialMatch).delete()
        db.query(AIAnalysis).delete()
        db.query(LostItem).delete()
        db.query(FoundItem).delete()
        db.query(User).delete()
        db.commit()

    if db.query(User).count() > 0:
        return {"seeded": False, "message": "Database already populated."}

    now = datetime.now(timezone.utc)

    # Create demo users
    maya = User(
        name="Maya Chen",
        email="maya@findit.ai",
        password_hash=hash_password("Demo123!"),
        role="user",
        phone="+1-555-014-8821",
        city="Metro University Campus",
        avatar_color="#4338CA",
    )
    liam = User(
        name="Liam Patel",
        email="liam@findit.ai",
        password_hash=hash_password("Demo123!"),
        role="user",
        phone="+1-555-019-4412",
        city="Metro University Campus",
        avatar_color="#0D9488",
    )
    sofia = User(
        name="Sofia Alvarez",
        email="sofia@findit.ai",
        password_hash=hash_password("Demo123!"),
        role="user",
        phone="+1-555-018-3309",
        city="Downtown Transit Hub",
        avatar_color="#2563EB",
    )
    admin = User(
        name="Dr. Elena Vance",
        email="admin@findit.ai",
        password_hash=hash_password("Admin123!"),
        role="admin",
        phone="+1-555-010-9900",
        city="Campus Security HQ",
        avatar_color="#1E293B",
    )
    db.add_all([maya, liam, sofia, admin])
    db.commit()
    for u in (maya, liam, sofia, admin):
        db.refresh(u)

    # Generate real demo PNG images
    img_lost_bag = _generate_demo_image("lost_laptop_bag.png", "laptop_bag", 0)
    img_found_bag = _generate_demo_image("found_laptop_bag.png", "laptop_bag", 1)
    img_lost_buds = _generate_demo_image("lost_earbuds.png", "earbuds", 0)
    img_found_buds = _generate_demo_image("found_earbuds.png", "earbuds", 1)
    img_lost_wallet = _generate_demo_image("lost_wallet.png", "wallet", 0)
    img_found_wallet = _generate_demo_image("found_wallet.png", "wallet", 1)
    img_lost_passport = _generate_demo_image("lost_passport.png", "passport", 0)
    img_found_passport = _generate_demo_image("found_passport.png", "passport", 1)
    img_lost_watch = _generate_demo_image("lost_watch.png", "watch", 0)
    img_found_watch = _generate_demo_image("found_watch.png", "watch", 1)
    img_lost_ring = _generate_demo_image("lost_ring.png", "ring", 0)
    img_found_glasses = _generate_demo_image("found_glasses.png", "glasses", 0)

    # 6 Lost Items
    lost_items = [
        LostItem(
            user_id=maya.id,
            item_name="Black Targus 15-inch Laptop Bag",
            category="Bags",
            description="Matte black padded nylon laptop bag with silver front zipper and small red zipper pull. Lost near the Science Library study lounge.",
            image_url=img_lost_bag,
            lost_at=now - timedelta(hours=18),
            location_name="Science Library Atrium",
            latitude=37.8719,
            longitude=-122.2585,
            identifying_characteristics=(
                "Inside front pocket has a blue Moleskine notebook with initials M.C.; "
                "Silver luggage tag behind strap reads room 402B; "
                "USB-C Logitech dongle inside inner mesh pouch"
            ),
            contact_preference="In-App Masked Relay",
        ),
        LostItem(
            user_id=maya.id,
            item_name="Apple AirPods Pro (2nd Gen)",
            category="Electronics",
            description="White wireless earbuds inside charging case, dropped somewhere along the Engineering Quad walkway.",
            image_url=img_lost_buds,
            lost_at=now - timedelta(days=1, hours=6),
            location_name="Engineering Quad Walkway",
            latitude=37.8741,
            longitude=-122.2591,
            identifying_characteristics=(
                "Laser engraving inside lid says 'MAYACHEN-24'; "
                "Left earbud has a tiny scuff on stem; "
                "Serial ends in 94K2"
            ),
            contact_preference="In-App Masked Relay",
        ),
        LostItem(
            user_id=sofia.id,
            item_name="Brown Leather Bifold Wallet",
            category="Accessories",
            description="Classic cognac brown leather wallet containing transit card and receipts, lost near Central Metro Platform B.",
            image_url=img_lost_wallet,
            lost_at=now - timedelta(days=2, hours=4),
            location_name="Central Metro Station",
            latitude=37.8698,
            longitude=-122.2675,
            identifying_characteristics=(
                "Gold foil initials S.A. stamped inside right fold; "
                "Contains library card ending in 7731; "
                "Torn vintage coffee punch card in hidden slot"
            ),
            contact_preference="In-App Masked Relay",
        ),
        LostItem(
            user_id=maya.id,
            item_name="Navy Blue Passport & Travel Folder",
            category="Documents",
            description="Navy blue passport booklet inside clear protective sleeve, misplaced at Student Union Cafe.",
            image_url=img_lost_passport,
            lost_at=now - timedelta(days=4),
            location_name="Student Union Cafe",
            latitude=37.8691,
            longitude=-122.2598,
            identifying_characteristics=(
                "Passport holder has a yellow baggage claim sticker from SFO; "
                "Boarding pass stub inside back flap; "
                "Last 4 digits of passport are 4819"
            ),
            contact_preference="Campus Security Desk",
        ),
        LostItem(
            user_id=sofia.id,
            item_name="Garmin Smartwatch (Navy Strap)",
            category="Electronics",
            description="Silver bezel smartwatch with dark blue silicone sports strap, left in Campus Gym locker bench.",
            image_url=img_lost_watch,
            lost_at=now - timedelta(days=3, hours=10),
            location_name="Recreational Sports Center",
            latitude=37.8685,
            longitude=-122.2624,
            identifying_characteristics=(
                "Custom watch face shows step goal 12500; "
                "Small scratch near top-right bezel at 2 o'clock; "
                "Back casing serial ends in 618"
            ),
            contact_preference="In-App Masked Relay",
        ),
        LostItem(
            user_id=maya.id,
            item_name="18k Gold Heirloom Band Ring",
            category="Jewellery",
            description="Simple polished gold wedding-style band ring, slipped off near Botanical Conservatory fountain.",
            image_url=img_lost_ring,
            lost_at=now - timedelta(days=6),
            location_name="Botanical Conservatory",
            latitude=37.8755,
            longitude=-122.2440,
            identifying_characteristics=(
                "Inner band engraved '10.14.2019 Always'; "
                "Size 6.5 with tiny hallmark stamp 750"
            ),
            contact_preference="In-App Masked Relay",
        ),
    ]
    db.add_all(lost_items)
    db.commit()
    for li in lost_items:
        db.refresh(li)

    # 6 Found Items
    found_items = [
        FoundItem(
            user_id=liam.id,
            item_name="Black Padded Laptop Messenger Bag",
            category="Bags",
            description="Found a matte black nylon laptop shoulder bag with silver zipper and small red accent pull under a study table in Science Library.",
            image_url=img_found_bag,
            found_at=now - timedelta(hours=14),
            location_name="Science Library 2nd Floor",
            latitude=37.8721,
            longitude=-122.2583,
            distinctive_features="Silver front pocket zip with red fabric pull tag; black shoulder strap attached",
            current_status="Safely held by finder",
            handover_preference="Science Library Info Desk",
        ),
        FoundItem(
            user_id=liam.id,
            item_name="White Wireless Earbuds Charging Case",
            category="Electronics",
            description="Found white AirPods-style wireless earbuds charging case beside a bench on the Engineering Quad path.",
            image_url=img_found_buds,
            found_at=now - timedelta(days=1, hours=2),
            location_name="Engineering Quad Bench",
            latitude=37.8740,
            longitude=-122.2593,
            distinctive_features="Green LED indicator lights up; faint scuff on back hinge",
            current_status="Dropped at Campus Security",
            handover_preference="Campus Security Front Desk",
        ),
        FoundItem(
            user_id=liam.id,
            item_name="Cognac Brown Leather Wallet",
            category="Accessories",
            description="Picked up a brown leather bifold wallet near Central Metro ticket kiosk.",
            image_url=img_found_wallet,
            found_at=now - timedelta(days=2),
            location_name="Central Metro Ticket Kiosk",
            latitude=37.8699,
            longitude=-122.2672,
            distinctive_features="Stitched brown leather exterior, slightly worn corners",
            current_status="Safely held by finder",
            handover_preference="Central Metro Security Booth",
        ),
        FoundItem(
            user_id=sofia.id,
            item_name="Blue Passport Booklet in Sleeve",
            category="Documents",
            description="Found a navy passport booklet inside a clear plastic cover on a booth seat at Student Union Cafe.",
            image_url=img_found_passport,
            found_at=now - timedelta(days=3, hours=20),
            location_name="Student Union Cafe Booth 4",
            latitude=37.8692,
            longitude=-122.2597,
            distinctive_features="Gold emblem on navy cover, kept inside clear plastic sleeve",
            current_status="Dropped at Campus Security",
            handover_preference="Campus Security HQ",
        ),
        FoundItem(
            user_id=liam.id,
            item_name="Silver Fitness Smartwatch (Blue Band)",
            category="Electronics",
            description="Found a silver circular smartwatch with navy blue silicone band on locker bench.",
            image_url=img_found_watch,
            found_at=now - timedelta(days=3, hours=6),
            location_name="Sports Center Men/All-Gender Hallway",
            latitude=37.8687,
            longitude=-122.2621,
            distinctive_features="Circular silver casing, dark blue strap",
            current_status="At Sports Center Front Desk",
            handover_preference="Sports Center Reception",
        ),
        FoundItem(
            user_id=liam.id,
            item_name="Black Frame Prescription Eyeglasses",
            category="Accessories",
            description="Found black rectangular eyeglasses near Main Auditorium exit.",
            image_url=img_found_glasses,
            found_at=now - timedelta(days=2, hours=12),
            location_name="Main Auditorium Exit",
            latitude=37.8710,
            longitude=-122.2610,
            distinctive_features="Thick matte black frames with clear lenses",
            current_status="Safely held by finder",
            handover_preference="Student Union Desk",
        ),
    ]
    db.add_all(found_items)
    db.commit()
    for fi in found_items:
        db.refresh(fi)

    orchestrator = AgentOrchestrator(db)
    # Run real AI Analysis + Matching pipeline on each found item
    for fi in found_items:
        await orchestrator.run_report_pipeline("found", fi.id, trigger_event="demo_seed_pipeline")

    # Pre-populate a completed recovery on the Passport match & an initiated verification on the Wallet match
    # so judges immediately see both pending and recovered states!
    passport_match = (
        db.query(PotentialMatch)
        .filter(PotentialMatch.lost_item_id == lost_items[3].id, PotentialMatch.found_item_id == found_items[3].id)
        .first()
    )
    if passport_match:
        qs = await orchestrator.initiate_verification(passport_match.id, maya.id)
        await orchestrator.submit_verification_answers(
            passport_match.id,
            maya.id,
            [
                {"question_id": q.id, "answer": "Yellow SFO baggage sticker, boarding pass stub, digits 4819"}
                for q in qs
            ],
        )
        rec = db.query(RecoveryRecord).filter(RecoveryRecord.match_id == passport_match.id).first()
        if rec:
            orchestrator.schedule_handover(rec.id, "Maya C.", "Campus Security HQ", "Yesterday 4:30 PM", "Verified ID at desk")
            orchestrator.confirm_recovery(rec.id, maya.id)

    # Also create a borderline/suspicious claim on the Wallet so Admin Dashboard immediately has an escalated case to inspect!
    wallet_match = (
        db.query(PotentialMatch)
        .filter(PotentialMatch.lost_item_id == lost_items[2].id, PotentialMatch.found_item_id == found_items[2].id)
        .first()
    )
    if wallet_match:
        wqs = await orchestrator.initiate_verification(wallet_match.id, liam.id)
        await orchestrator.submit_verification_answers(
            wallet_match.id,
            liam.id,
            [
                {"question_id": q.id, "answer": "maybe initials K.T. and card 9999"}
                for q in wqs
            ],
        )

    return {
        "seeded": True,
        "lost_items": len(lost_items),
        "found_items": len(found_items),
        "matches": db.query(PotentialMatch).count(),
        "notifications": db.query(Notification).count(),
    }
