import pytest

from apps.core.context_processors import whatsapp_url


def test_whatsapp_url_moroccan_formats():
    assert whatsapp_url("07 81 58 42 48") == "https://wa.me/212781584248"
    assert whatsapp_url("+212 7 81 58 42 48") == "https://wa.me/212781584248"
    assert whatsapp_url("00212781584248") == "https://wa.me/212781584248"
    assert whatsapp_url("") == ""


@pytest.mark.django_db
def test_footer_has_clickable_contact_icons(client):
    html = client.get("/").content.decode()
    assert 'href="mailto:contact.minara01@gmail.com"' in html
    assert 'href="https://wa.me/212781584248"' in html
    assert 'aria-label="WhatsApp : 07 81 58 42 48"' in html
    assert "#whatsapp" in html and "#mail" in html


@pytest.mark.django_db
def test_footer_hides_networks_without_address(client):
    html = client.get("/").content.decode()
    assert "Sirakoura sur Instagram" not in html


@pytest.mark.django_db
def test_footer_shows_configured_network(client, settings):
    settings.SOCIAL_LINKS = {
        **settings.SOCIAL_LINKS,
        "instagram": "https://www.instagram.com/exemple",
    }
    html = client.get("/").content.decode()
    assert 'href="https://www.instagram.com/exemple"' in html
    assert 'aria-label="Sirakoura sur Instagram"' in html
    assert 'rel="noopener noreferrer"' in html


@pytest.mark.django_db
def test_login_points_to_signup_form(client):
    html = client.get("/connexion/").content.decode()
    assert "https://forms.gle/b96rVLFBbHc9jSr56" in html
    assert "mailto:contact.minara01@gmail.com" in html


@pytest.mark.django_db
def test_install_banner_on_public_and_login_pages(client):
    for url in ("/", "/connexion/"):
        html = client.get(url).content.decode()
        assert "data-install-banner" in html
        assert "Télécharger l&#x27;application" in html or "Télécharger l'application" in html


@pytest.mark.django_db
def test_install_banner_absent_from_backoffice(editor_client):
    html = editor_client.get("/gestion/").content.decode()
    assert "data-install-banner" not in html
