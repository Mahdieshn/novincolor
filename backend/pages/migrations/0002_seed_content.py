from django.db import migrations

from pages.default_content import CONTACT, PAGES


def seed(apps, schema_editor):
    StaticPage = apps.get_model("pages", "StaticPage")
    PageSection = apps.get_model("pages", "PageSection")
    ContactInfo = apps.get_model("pages", "ContactInfo")
    SocialLink = apps.get_model("pages", "SocialLink")

    for slug, data in PAGES.items():
        page, created = StaticPage.objects.get_or_create(
            slug=slug,
            defaults={k: data[k] for k in ("title", "seo_title", "description", "intro")},
        )
        if not created:
            continue
        for order, s in enumerate(data["sections"], start=1):
            PageSection.objects.create(
                page=page,
                sort_order=order,
                heading=s["heading"],
                paragraphs="\n\n".join(s["paragraphs"]),
                items="\n".join(s["items"]),
            )

    if not ContactInfo.objects.exists():
        info = ContactInfo.objects.create(
            phone=CONTACT["phone"], mobile=CONTACT["mobile"], email=CONTACT["email"], address=CONTACT["address"]
        )
        for order, link in enumerate(CONTACT["social"], start=1):
            SocialLink.objects.create(contact=info, sort_order=order, **link)


class Migration(migrations.Migration):
    dependencies = [("pages", "0001_initial")]
    # Not reversible on purpose: undoing it would throw away text the shop owner has edited.
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
