"""Figure 6.4: population-weighted exposure of the 133 municipalities, 2022-2025.

Data: data/reference/tables/table_A_1_municipalities.csv. Roads and rivers: OpenStreetMap.
"""
from shared import data
from shared import maps as mp
from shared.style import CFG, FS, UNIT, YEARS, no2_classes, save

C = CFG["fig6_4"]


def municipal_pwe():
    """Municipalities with the columns name, ring, pwe and geometry."""
    t = data.table("A_1_municipalities")
    return data.municipalities()[["pro_com", "name", "ring", "geometry"]].merge(t[["pro_com", "pwe"]], on="pro_com", validate="one_to_one")


def draw():
    m, (cmap, norm) = municipal_pwe(), no2_classes()
    fig, ax, legend = mp.overview()
    m.plot(ax=ax, color=[cmap(norm(v)) for v in m["pwe"]], ec=mp.MUNICIPALITY, lw=mp.M["municipality_lw"], zorder=2)
    mp.set_extent(ax)
    mp.basemap_lines(ax)
    mp.outline(ax)
    mp.ring_lines(ax, C["ring_lw"])
    mp.outside_names(ax)
    mp.town_names(ax)
    ranked = m.sort_values("pwe")
    for key, row in (("lowest", ranked.iloc[0]), ("highest", ranked.iloc[-1])):
        (x, y), inside = C["extremes"][key]["xy"], row.geometry.representative_point()
        ax.plot([x, inside.x], [y, inside.y], color=mp.OUTLINE, lw=0.4, zorder=12, solid_capstyle="round")
        ax.text(x, y, f"{row['name']}\n({key})", ha="left", va=C["extremes"][key]["va"], fontsize=FS, zorder=13, path_effects=mp.halo(1.6))
    mp.graticule(ax, 10, 10)
    mp.north_and_scale(ax)
    mp.legend_column(legend, [(f"Municipal PWE,\n{YEARS[0]}–{YEARS[-1]} ({UNIT})", mp.no2_handles(), dict(labelspacing=C["legend_labelspacing"])),
                              (None, mp.boundary_handles(C["ring_lw"]) + mp.basemap_handles(), dict(handlelength=C["legend_handlelength"]))])
    save(fig, "fig6_4_municipal_pwe")


if __name__ == "__main__":
    draw()
