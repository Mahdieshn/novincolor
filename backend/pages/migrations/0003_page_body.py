from django.db import migrations, models


def sections_to_body(apps, schema_editor):
    StaticPage = apps.get_model("pages", "StaticPage")
    for page in StaticPage.objects.all():
        blocks = []
        for s in page.sections.order_by("sort_order", "id"):
            lines = [f"## {s.heading}"] if s.heading else []
            if s.paragraphs.strip():
                lines.append(s.paragraphs.strip())
            if s.items.strip():
                if s.paragraphs.strip():
                    lines.append("")
                lines += [f"- {i.strip()}" for i in s.items.splitlines() if i.strip()]
            blocks.append("\n".join(lines))
        page.body = "\n\n".join(blocks)
        page.save(update_fields=["body"])


class Migration(migrations.Migration):
    dependencies = [("pages", "0002_seed_content")]
    operations = [
        migrations.AddField(
            model_name="staticpage",
            name="body",
            field=models.TextField(
                blank=True,
                verbose_name="متن صفحه",
                help_text="عنوان هر بخش را با ## شروع کنید (در سوالات متداول: خود سوال و زیر آن پاسخ). "
                "پاراگراف‌ها را با یک خط خالی جدا کنید. هر مورد فهرست نقطه‌ای را در یک خط با - شروع کنید.",
            ),
        ),
        migrations.RunPython(sections_to_body, migrations.RunPython.noop),
        migrations.DeleteModel(name="PageSection"),
    ]
