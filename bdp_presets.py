"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Alle Regler der Demo stehen in SETTING_SPECS (auch die der Experimente im Hauptbereich, die ein Preset setzt): `aktives_preset` vergleicht jeden dieser Regler mit dem Preset."""

import random
from dataclasses import dataclass

import streamlit as st

import bdp_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None  # bei Auswahlreglern die erlaubten Werte


SETTING_SPECS = {
    "form_select": SettingSpec("form", str, C.DEFAULT_FORM, options=C.FORMEN),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "aufgabe_select": SettingSpec("aufgabe", str, C.DEFAULT_AUFGABE, options=C.AUFGABEN),
    "kap_slider": SettingSpec("kap", int, C.DEFAULT_KAP, C.KAP_MIN, C.KAP_MAX),
    "bp_graph_select": SettingSpec("bpg", str, C.DEFAULT_BP_GRAPH, options=C.BP_GRAPHEN),
    "bp_j_slider": SettingSpec("bpj", float, C.DEFAULT_BP_J, C.BP_J_MIN, C.BP_J_MAX),
    "bp_kopplung_radio": SettingSpec("bpk", str, C.DEFAULT_BP_KOPPLUNG, options=C.BP_KOPPLUNGEN),
    "bp_daempfung_slider": SettingSpec("bpd", float, C.DEFAULT_BP_DAEMPFUNG, 0.0, C.BP_DAEMPFUNG_MAX),
}
PRESET_KEYS = {
    "form": "form_select", "n": "n_slider", "seed": "seed_input", "aufgabe": "aufgabe_select", "kap": "kap_slider",
    "bp_graph": "bp_graph_select", "bp_j": "bp_j_slider", "bp_kopplung": "bp_kopplung_radio", "bp_daempfung": "bp_daempfung_slider",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def begrenzen(spec: SettingSpec, value):
    """Wert einer Adresszeile auf die Reglergrenzen bzw. erlaubten Auswahlwerte begrenzen; None, wenn er nicht passt."""
    if spec.options is not None:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = begrenzen(spec, spec.caster(qp[spec.url_param]))
            except (ValueError, TypeError):
                continue
            if value is not None:
                st.session_state[state_key] = value
    if st.session_state.get("form_select") == C.HANDBEISPIEL:
        st.session_state["n_slider"] = C.HANDBEISPIEL_N  # das Handbeispiel ist fest: sein Regler n ist gesperrt und steht auf 6
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler, auch den, zu dem das Preset nichts sagt (dann auf seinen Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def form_geaendert():
    """Wird das Handbeispiel gewählt, steht n wieder auf 6 (das Handbeispiel ist fest)."""
    if st.session_state.get("form_select") == C.HANDBEISPIEL:
        st.session_state["n_slider"] = C.HANDBEISPIEL_N


def handbeispiel_verlassen():
    """Wer n oder den Zufalls-Seed ändert, will einen gezogenen Baum: die Form wechselt vom festen Handbeispiel auf „gleichverteilt“."""
    if st.session_state.get("form_select") == C.HANDBEISPIEL:
        st.session_state["form_select"] = "gleichverteilt"


def randomize_seed():
    """Neuer Zufalls-Seed; beim festen Handbeispiel wechselt die Form auf „gleichverteilt“ (sonst gäbe der Knopf keine Wirkung)."""
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
    if st.session_state.get("form_select") == C.HANDBEISPIEL:
        st.session_state["form_select"] = "gleichverteilt"
        st.session_state["n_slider"] = max(st.session_state.get("n_slider", C.HANDBEISPIEL_N), 12)
