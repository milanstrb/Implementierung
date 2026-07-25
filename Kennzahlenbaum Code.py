from __future__ import annotations
from gettext import install
from typing import Callable, Optional, List
import json

import pip


class KPINode:
    """Ein Knoten im Kennzahlenbaum (Blatt oder Zwischenknoten)."""

    def node(
        self,
        name: str, # Name der Kennzahl
        value: Optional[float] = None, # Wert der Kennzahl
        unit: str = "", # Einheit der Kennzahl
        aggregation: str = "sum", #Berechnung der Kennzahl
       # weight: float = 1.0,
        description: str = "", # Beschreibung/Quelle der Kennzahl
    ):
        # Übergebene Werte werden im Objekt gespeichert
        self.name = name
        self._value = value
        self.unit = unit
        self.aggregation = aggregation
       # self.weight = weight
        self.description = description

        self.children: List["KPINode"] = []
        self.parent: Optional["KPINode"] = None
        self._custom_func: Optional[Callable[[List[float]], float]] = None

    # ------------------------------------------------------------------
    # Baumstruktur aufbauen
    # ------------------------------------------------------------------
    # Erstellung eines Kindknotens
    def add_child(self, child: "KPINode") -> "KPINode":
        child.parent = self
        self.children.append(child)
        return child
    # Erstellung mehrerer Kindknoten auf einmal
    def add_children(self, *children: "KPINode") -> "KPINode":
        for c in children:
            self.add_child(c)
        return self
    # Setzt eigene Aggregationsfunktion
    def set_custom_aggregation(self, func: Callable[[List[float]], float]) -> None:
        self.aggregation = "custom"
        self._custom_func = func

    def is_leaf(self) -> bool:
        return len(self.children) == 0

    # ------------------------------------------------------------------
    # Wertberechnung
    # ------------------------------------------------------------------
    @property
    def value(self) -> float:
       # Berechneter oder gespeicherter Wert des Knotens
        if self.is_leaf():
            if self._value is None:
                raise ValueError(f"Blattknoten '{self.name}' hat keinen Wert.")
            return self._value

        child_values = [c.value for c in self.children]

        if self.aggregation == "sum":
            return sum(child_values)

        elif self.aggregation == "weighted_average":
            weights = [c.weight for c in self.children]
            total_weight = sum(weights)
            if total_weight == 0:
                raise ValueError(f"Summe der Gewichte bei '{self.name}' ist 0.")
            return sum(v * w for v, w in zip(child_values, weights)) / total_weight

        elif self.aggregation == "custom":
            if self._custom_func is None:
                raise ValueError(f"Knoten '{self.name}' hat aggregation='custom', "
                                  f"aber keine Funktion via set_custom_aggregation() gesetzt.")
            return self._custom_func(child_values)

        else:
            raise ValueError(f"Unbekannte Aggregationsregel: {self.aggregation}")

    @value.setter
    def value(self, new_value: float) -> None:
        # Setzen eines Blattwerts
        if not self.is_leaf():
            raise ValueError(f"'{self.name}' hat Kinder – Wert wird berechnet, "
                              f"nicht gesetzt. Ändere stattdessen die Blattwerte.")
        self._value = new_value

    # ------------------------------------------------------------------
    # Suche / Navigation
    # ------------------------------------------------------------------
    def find(self, name: str) -> Optional["KPINode"]:
        # rekursive Tiefensuche mit einem gegebnen Knotennamen
        if self.name == name:
            return self
        for child in self.children:
            found = child.find(name)
            if found is not None:
                return found
        return None

    def path(self) -> List[str]:
        # gibt den Pfad von der Wurzel bis zum genannten Knoten
        node, chain = self, [self.name]
        while node.parent is not None:
            node = node.parent
            chain.append(node.name)
        return list(reversed(chain))

    # ------------------------------------------------------------------
    # Darstellung / Export
    # ------------------------------------------------------------------
    def print_tree(self, indent: int = 0) -> None:
        # Gibt den Baum inkl. berechneter Werte eingerückt aus
        prefix = "  " * indent + ("└─ " if indent else "")
        unit = f" {self.unit}" if self.unit else ""
        print(f"{prefix}{self.name}: {self.value:.3f}{unit}")
        for child in self.children:
            child.print_tree(indent + 1)

    def to_dict(self) -> dict:
        # Exportiert den Teilbaum als verschachteltes dict (z. B. für JSON/Web-UI)
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "aggregation": self.aggregation,
            "weight": self.weight,
            "description": self.description,
            "children": [c.to_dict() for c in self.children],
        }

    def to_json(self, **kwargs) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, **kwargs)

    def __repr__(self) -> str:
        return f"KPINode(name={self.name!r}, value={self.value:.3f}, unit={self.unit!r})"

    # ------------------------------------------------------------------
    # Visualisierung
    # ------------------------------------------------------------------
    def visualize(
        self,
        filename: str = "kennzahlenbaum",
        fmt: str = "png",
        depth_colors: Optional[dict] = None,
        rankdir: str = "TB",
    ) -> str:
    
        # Rendert den Baum als Graphviz-Diagramm und speichert ihn als Bilddatei.

        # Args:
        #    filename: Zieldateiname ohne Endung (Graphviz hängt sie selbst an).
        #    fmt: Ausgabeformat, z. B. "png", "svg", "pdf".
         #   depth_colors: Optionales dict {tiefe: farbe}, um Ebenen farblich
        #                  abzuheben. Standard: automatische Blautöne pro Ebene.
         #   rankdir: Ausrichtung des Baums – "TB" (top-bottom) oder "LR"
        #              (left-right, praktisch bei sehr breiten Bäumen).

        #Returns:
        #    Pfad der erzeugten Bilddatei.
   
        import graphviz

        default_colors = {       
            0: "#2c3e50",  # Wurzel
            1: "#2980b9",  # z.B. Ökonomisch / Ökologisch
            2: "#27ae60",
            3: "#8e44ad",
            4: "#c0392b",
        }
        colors = depth_colors or default_colors

        g = graphviz.Digraph("Kennzahlenbaum")
        g.attr(rankdir=rankdir, fontname="Helvetica")
        g.attr("node", fontname="Helvetica", style="filled", fontcolor="white",
               shape="box", margin="0.15,0.08")
        g.attr("edge", fontname="Helvetica", fontsize="10")

        def node_id(node: "KPINode") -> str:
            # Eindeutige ID über Objekt-id(), da Namen doppelt vorkommen könnten
            return f"n{id(node)}"

        def add(node: "KPINode", depth: int) -> None:
            color = colors.get(depth, colors[max(colors.keys())])
            unit = f" {node.unit}" if node.unit else ""
            label = f"{node.name}\\n{node.value:.2f}{unit}"
            g.node(node_id(node), label=label, fillcolor=color)
            for child in node.children:
                add(child, depth + 1)
                edge_label = ""
                if not child.is_leaf():
                    edge_label = {
                        "sum": "Σ",
                        "weighted_average": "⌀ (gew.)",
                        "custom": "f(x)",
                    }.get(child.aggregation, "")
                g.edge(node_id(node), node_id(child), label=edge_label)

        add(self, 0)

        output_path = g.render(filename=filename, format=fmt, cleanup=True)
        return output_path

# Aufbau Kennzahlenbaum

def build_kpiTree() -> KPINode:
    # Beispielhafte Struktur eines Kennzahlenbaums
    root = KPINode("Kennzahlenbaum", aggregation="")

    # Ökonomische Kennzahlen
    oekonomisch = KPINode("Ökonomische Kennzahlen", aggregation="")

    # Erste Ebene
    mittelbedarf = KPINode("Mittelbedarf", value=0, unit="€/Jahr")
    herstellkosten = KPINode("Herstellkosten", value=0, unit="€")
    logistikkosten = KPINode("Logistikkosten", value=0, unit="€/t") 
    oekonomisch.add_children(
        mittelbedarf,
        herstellkosten,
        logistikkosten,
    )

    # Zweite Ebene 
    # 1.1 Mittelbedarf
    entwicklungskosten = KPINode("Entwicklungskosten", value=0, unit="€/jahr")
    infrastrukturkosten = KPINode("Infrastrukturkosten", value=0, unit="€/Jahr")
    mittelbedarf.add_children(
        entwicklungskosten,
        infrastrukturkosten
    )
    # 1.2 Herstellkosten
    materialkosten = KPINode("Materialkosten", value=0, unit="€")
    fertigungskosten = KPINode("Fertigungskosten", value=0, unit="€")
    herstellkosten.add_children(
        materialkosten,
        fertigungskosten
    )   
    # 1.3 Logistikkosten
    interne_logistik = KPINode("Interne Logistikk", value=0, unit="")
    externe_logistik = KPINode("Externe Logistik", value=0, unit="")   
    logistikkosten.add_children(
        interne_logistik,
        externe_logistik,
    )

    #Dritte Ebene
    # 1.1.1 Entwicklungskosten
    testing = KPINode("Testing", value=0, unit="€")
    freigaben = KPINode("Freigaben", value=0, unit="€")
    personalkosten_entwicklung = KPINode("Personalkosten", value=0, unit="€")
    sonstige_entwicklungskosten = KPINode("Sonstige Entwicklungskosten", value=0, unit="€")
    entwicklungsdauer = KPINode("Entwicklungsdauer", value=0, unit="Jahre")
    entwicklungskosten.add_children(
        testing,
        freigaben,
        personalkosten_entwicklung,
        sonstige_entwicklungskosten,
        entwicklungsdauer
    )

    # 1.1.2 Infrastrukturkosten
    gebaeudefootprint = KPINode("Gebäudefootprint", value=0, unit="")
    kalkulatorische_miete = KPINode("Kalkulatorische Miete", value=0, unit="€/Jahr")
    anlageninvest = KPINode("Anlageninvest", value=0, unit="€")
    abschreibung = KPINode("Abschreibung", value=0, unit="€/Jahr")
    # zu Abschreibungen:
    nutzungsdauer = KPINode("Nutzungsdauer", value=0, unit="Jahre")
    abschreibung.add_child(nutzungsdauer)   
    # weiter zu den Infrastrukturkosten
    standortspezifische_nebenkosten = KPINode("Standortspezifische Nebenkosten", value=0, unit="€")
    instandhaltungskosten = KPINode("Instandhaltungskosten", value=0, unit="€/Jahr")
    infrastrukturkosten.add_children(
        gebaeudefootprint,
        kalkulatorische_miete,
        anlageninvest,
        abschreibung,
        standortspezifische_nebenkosten,
        instandhaltungskosten
    )
    # 1.2.1 Materialkosten 
    halbzeuge = KPINode("Halbzeuge", value=0, unit="")
    rohmaterialien = KPINode("Rohmaterialien", value=0, unit="")
    materialkosten.add_children(
        halbzeuge,
        rohmaterialien
    )
    # 1.2.2 Fertigungskosten
    energiekosten = KPINode("Energiekosten", value=0, unit="€")
    personalkosten_fertigung = KPINode("Personalkosten", value=0, unit="€")
    maschinenkosten = KPINode("Maschinenkosten", value=0, unit="€")
    kosten_fuer_qualitaetssicherung = KPINode("Kosten für Qualitätssicherung", value=0, unit="€")
    fertigungskosten.add_children(
        energiekosten,
        personalkosten_fertigung,
        maschinenkosten,
        kosten_fuer_qualitaetssicherung
    )
    # 1.3.1 Interne Logistik
    kostenfaktor_interne_logistik = KPINode("Kostenfaktor interne Logistik", value=0, unit="€")
    interne_logistik.add_child(kostenfaktor_interne_logistik)
    # 1.3.2 Externe Logistik
    transportmittel = KPINode("Transportmittel", value=0, unit="")
    transportstrecke = KPINode("Transportstrecke", value=0, unit="km")
    gewicht_der_fracht = KPINode("Gewicht der Fracht", value=0, unit="t")
    externe_logistik.add_children(
        transportmittel,
        transportstrecke,
        gewicht_der_fracht
    )

    # Vierte Ebene
    # 1.2.1.1 Halbzeuge
    menge_halbzeuge = KPINode("Menge Halbzeuge", value=0, unit="t")
    preis_halbzeuge = KPINode("Preis Halbzeuge", value=0, unit="€")
    # Zum Preis
    zuschläge_halbzeuge = KPINode("Zuschläge Halbzeuge", value=0, unit="€")
    preis_halbzeuge.add_child(zuschläge_halbzeuge)
    # Weiter zu den Halbzeugen
    entsorgungskosten_halbzeuge = KPINode("Entsorgungskosten Halbzeuge", value=0, unit="€")
    schrotterloes_halbzeuge = KPINode("Schrotterlös Halbzeuge", value=0, unit="-€")
    halbzeuge.add_children(
        menge_halbzeuge,
        preis_halbzeuge,
        entsorgungskosten_halbzeuge,
        schrotterloes_halbzeuge
    )  
    # 1.2.1.2 Rohmaterialien
    menge_rohmaterialien = KPINode("Menge Rohmaterialien", value=0, unit="t")
    preis_rohmaterialien = KPINode("Preis Rohmaterialien", value=0, unit="€")
    # Zum Preis 
    zuschläge_rohmaterialien = KPINode("Zuschläge Rohmaterialien", value=0, unit="€")
    preis_rohmaterialien.add_child(zuschläge_rohmaterialien)
    # Weiter zu den Rohmaterialien
    entsorgungskosten_rohmaterialien = KPINode("Entsorgungskosten Rohmaterialien", value=0, unit="€")
    schrotterloes_rohmaterialien = KPINode("Schrotterlös Rohmaterialien", value=0, unit="-€")
    rohmaterialausnutzung = KPINode("Rohmaterialausnutzung", value=0, unit="%")
    rezyklierbarkeit_rohmaterialien = KPINode("Rezyklierbarkeit Rohmaterialien", value=0, unit="%")   
    rohmaterialien.add_children(
        menge_rohmaterialien,
        preis_rohmaterialien,
        entsorgungskosten_rohmaterialien,
        schrotterloes_rohmaterialien,
        rohmaterialausnutzung,
        rezyklierbarkeit_rohmaterialien
    )
    # 1.2.2.1 Energiekosten
    thermische_energie = KPINode("Thermische Energie", value=0, unit="")
    elektrische_energie = KPINode("Elektrische Energie", value=0, unit="")
    energiekosten.add_children(
        thermische_energie,
        elektrische_energie
    )
    # 1.2.2.2 Personalkosten Fertigung
    anzahl_mitarbeiter_fertigung = KPINode("Anzahl Mitarbeiter Fertigung", value=0, unit="Stück")
    arbeitszeit_pro_stück = KPINode("Arbeitszeit pro Stück", value=0, unit="min/Stück")
    mitarbeiterstundensatz_fertigung = KPINode("Mitarbeiterstundensatz Fertigung", value=0, unit="€/h")
    schulungskosten_fertigung = KPINode("Schulungskosten Fertigung", value=0, unit="€")
    personalkosten_fertigung.add_children(
        anzahl_mitarbeiter_fertigung,
        arbeitszeit_pro_stück,
        mitarbeiterstundensatz_fertigung,
        schulungskosten_fertigung
    )
    # 1.2.2.3 Maschinenkosten
    laufzeit_pro_stück = KPINode("Laufzeit pro Stück", value=0, unit="min/Stück")
    maschinenstundensatz = KPINode("Maschinenstundensatz", value=0, unit="€/h")
    rüstkosten = KPINode("Rüstkosten", value=0, unit="€")
    wartungskosten = KPINode("Wartungskosten", value=0, unit="€/Jahr")
    maschinenkosten.add_children(
        laufzeit_pro_stück,
        maschinenstundensatz,
        rüstkosten,
        wartungskosten
    )
    # 1.2.2.4 Kosten für Qualitätssicherung
    prüfkosten = KPINode("Prüfkosten", value=0, unit="€/h")
    prüfzeit = KPINode("Prüfzeit", value=0, unit="h")
    prüfstandkosten = KPINode("Prüfstandkosten", value=0, unit="€/h")
    kosten_fuer_qualitaetssicherung.add_children(
        prüfkosten,
        prüfzeit,
        prüfstandkosten
    )
    # 1.3.2.1 Transportmittel
    transport_straße = KPINode("Transport Straße", value=0, unit="")
    transport_schiene = KPINode("Transport Schiene", value=0, unit="")
    transport_luft = KPINode("Transport Luft", value=0, unit="")
    transport_wasser = KPINode("Transport Wasser", value=0, unit="")
    transportmittel.add_children(
        transport_straße,
        transport_schiene,
        transport_luft,
        transport_wasser
    )   
    preis_pro_kilometer_transport = KPINode("Preis pro Kilometer Transport", value=0, unit="€/km")
    transport_straße.add_child(preis_pro_kilometer_transport)
    transport_schiene.add_child(preis_pro_kilometer_transport)
    transport_luft.add_child(preis_pro_kilometer_transport)
    transport_wasser.add_child(preis_pro_kilometer_transport)

    # Fünfte Ebene
    energieträger = KPINode("Energieträger", value=0, unit="")
    preis_pro_kwh = KPINode("Preis pro kWh", value=0, unit="€/kWh")
    # Energieträger 
    erneuerbare_energien = KPINode("Erneuerbare Energien", value=0, unit="")
    wasserkraft = KPINode("Wasserkraft", value=0, unit="")
    wasserkraft.add_child(preis_pro_kwh)   
    windkraft = KPINode("Windkraft", value=0, unit="")
    windkraft.add_child(preis_pro_kwh)
    solarenergie = KPINode("Solarenergie", value=0, unit="")
    solarenergie.add_child(preis_pro_kwh)
    biomasse = KPINode("Biomasse", value=0, unit="")
    biomasse.add_child(preis_pro_kwh)
    geothermie = KPINode("Geothermie", value=0, unit="")
    geothermie.add_child(preis_pro_kwh)
    erneuerbare_energien.add_children(
        wasserkraft,
        windkraft,
        solarenergie,
        biomasse,
        geothermie
    )

    fossile_energien = KPINode("Fossile Energien", value=0, unit="")
    erdöl = KPINode("Erdöl", value=0, unit="")
    erdöl.add_child(preis_pro_kwh)
    erdgas = KPINode("Erdgas", value=0, unit="")
    erdgas.add_child(preis_pro_kwh)
    braunkohle = KPINode("Braunkohle", value=0, unit="")
    braunkohle.add_child(preis_pro_kwh)
    steinkohle = KPINode("Steinkohle", value=0, unit="")
    steinkohle.add_child(preis_pro_kwh)
    fossile_energien.add_children(
        erdöl,
        erdgas, 
        braunkohle,
        steinkohle
    )

    kernenergie = KPINode("Kernenergie", value=0, unit="")
    kernenergie.add_child(preis_pro_kwh)

    energieträger.add_children(
        erneuerbare_energien,
        fossile_energien,
        kernenergie
    )

    # 1.2.2.1.1 Thermische Energie
    druckluft = KPINode("Druckluft", value=0, unit="")
    wärme = KPINode("Wärme", value=0, unit="")
    kühlung = KPINode("Kühlung", value=0, unit="")
    thermische_energie.add_children(
        druckluft,
        wärme,
        kühlung
    )
    # druckluft
    druckluft_verbrauch = KPINode("Druckluftverbrauch", value=0, unit="kWh")
    druck = KPINode("Druck", value=0, unit="bar")
    volumenstrom = KPINode("Volumenstrom", value=0, unit="m³/h")
    taupunkt = KPINode("Taupunkt", value=0, unit="°C")
    druckluft_qualität = KPINode("Druckluftqualität", value=0, unit="")
    druckluft.add_children(
        druckluft_verbrauch,
        energieträger,
        druck,
        volumenstrom,
        taupunkt,
        druckluft_qualität
    )
    # Wärme
    wärmeverbrauch = KPINode("Wärmeverbrauch", value=0, unit="kWh")
    wärme.add_children(
        wärmeverbrauch,
        energieträger
    )
    # Kühlung
    kühlverbrauch = KPINode("Kühlverbrauch", value=0, unit="kWh")
    kühlmittel = KPINode("Kühlmittel", value=0, unit="")
    # kühlmittel

    wasser_kühlung = KPINode("Wasserkühlung", value=0, unit="l")
    # Preis Wasserkühlung
    preis_wasserkühlung = KPINode("Preis Wasserkühlung", value=0, unit="€/l")
    wasser_kühlung.add_child(preis_wasserkühlung)
    
    öl_kühlung = KPINode("Ölkühlung", value=0, unit="l")
    # Preis Ölkühlung
    preis_ölkühlung = KPINode("Preis Ölkühlung", value=0, unit="€/l")
    öl_kühlung.add_child(preis_ölkühlung)

    luft_kühlung = KPINode("Luftkühlung", value=0, unit="m³")
    # Preis Luftkühlung
    preis_luftkühlung = KPINode("Preis Luftkühlung", value=0, unit="€/m³")
    luft_kühlung.add_child(preis_luftkühlung)

    kühlmittel.add_children(
        wasser_kühlung,
        öl_kühlung,
        luft_kühlung
    )
    kühlung.add_children(
        kühlverbrauch,
        energieträger,
        kühlmittel
    )   
    