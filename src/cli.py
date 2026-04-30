"""gmb-autoposter CLI."""

from __future__ import annotations

from pathlib import Path

import click
import yaml

from . import generate as gen_mod
from . import publish


@click.group()
def cli() -> None:
    """Daily Google Business Profile post generator + scheduler."""


@cli.command()
@click.argument("config_yaml", type=click.Path(exists=True, path_type=Path))
@click.option("--hint", default="", help="Today's hint (optional, e.g. 'St. Patrick's Day, green specials')")
@click.option("--dry-run", is_flag=True, help="Generate but don't publish")
def post(config_yaml: Path, hint: str, dry_run: bool) -> None:
    """Generate today's post and (unless --dry-run) publish it."""
    cfg = yaml.safe_load(config_yaml.read_text(encoding="utf-8"))
    p = gen_mod.generate(
        business_name=cfg["business_name"],
        business_type=cfg["business_type"],
        hint=hint,
        booking_url=cfg.get("booking_url"),
    )
    click.echo(f"[type={p.type}]\n{p.summary}\n")
    if p.cta_label:
        click.echo(f"CTA: {p.cta_label} → {p.cta_url}")

    if dry_run:
        click.echo("\n(dry-run; not published)")
        return

    res = publish.publish_post(
        account_id=cfg["account_id"],
        location_id=cfg["location_id"],
        oauth_token=cfg["oauth_token"],
        summary=p.summary,
        cta_label=p.cta_label,
        cta_url=p.cta_url,
        topic_type=p.type,
    )
    click.echo(f"\npublished: {res.get('name', res)}")


if __name__ == "__main__":
    cli()
