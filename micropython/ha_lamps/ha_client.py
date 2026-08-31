import urequests
import secrets


def _headers():
    return {
        "Authorization": "Bearer " + secrets.HA_TOKEN,
        "Content-Type": "application/json",
    }


def get_state(entity_id):
    url = secrets.HA_URL + "/api/states/" + entity_id
    r = urequests.get(url, headers=_headers())
    try:
        return r.json()
    finally:
        r.close()


def turn_on(entity_id, brightness_pct=None):
    url = secrets.HA_URL + "/api/services/light/turn_on"
    body = {"entity_id": entity_id}
    if brightness_pct is not None:
        body["brightness_pct"] = brightness_pct
    r = urequests.post(url, headers=_headers(), json=body)
    r.close()


def turn_off(entity_id):
    url = secrets.HA_URL + "/api/services/light/turn_off"
    r = urequests.post(url, headers=_headers(), json={"entity_id": entity_id})
    r.close()
