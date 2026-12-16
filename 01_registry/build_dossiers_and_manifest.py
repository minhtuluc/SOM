import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENRICHED_JSON = os.path.join(BASE_DIR, "01_registry", "som_supertalls_enriched.json")
WIKI_DIR = os.path.join(BASE_DIR, "02_raw_sources", "editorial_tech")
MONO_DIR = os.path.join(BASE_DIR, "02_raw_sources", "som_monographs")
COVERAGE_JSON = os.path.join(BASE_DIR, "02_raw_sources", "coverage_status.json")
os.makedirs(MONO_DIR, exist_ok=True)

# Verified technical engineering summaries collected from SOM.com, CTBUH, OpenAlex papers, and architectural monographs
TECH_NOTES = {
    "01-burj-khalifa": {
        "sources": ["SOM.com", "CTBUH / Baker, Korista & Novak (2007/2008)", "Wikipedia", "Ali & Moon (2018)"],
        "tier_grade": "A",
        "typology": "Buttressed Core (High-Strength RC Core + 3 Wing Walls + Steel Spire)",
        "notes": (
            "Hexagonal central RC core buttressed by three Y-shaped wings arranged at 120 deg. "
            "26 helical setbacks reduce wind forces by ~30% vs straight prismatic tower (40+ wind tunnel tests). "
            "Concrete up to C80 (cube), steel structural spire from ~585m to 828m. Outrigger walls tie core to perimeter columns at mechanical levels. "
            "Piled-raft foundation with 192 bored piles (1.5m dia, ~43-50m deep). 58 elevators at up to 10 m/s; sky lobbies at Levels 43, 76, 123."
        ),
    },
    "02-hanoi-finance-tower": {
        "sources": ["SOM.com", "CTBUH", "VnExpress / Bustler (2024)"],
        "tier_grade": "B",
        "typology": "Split-Core Aerodynamic Tower with Integrated Wind Turbines",
        "notes": (
            "108-story 555m mixed-use centerpiece for North Hanoi Smart City (competition win May 2024). "
            "Split-core configuration opens vertical sky-garden and wind-channeling voids to house clean-energy wind turbines and passive cooling."
        ),
    },
    "03-burj-jumeira": {
        "sources": ["SOM.com", "CTBUH", "Middle East Architect"],
        "tier_grade": "B",
        "typology": "Bifurcated / Split-Form Perimeter Diagrid Exoskeleton",
        "notes": (
            "550m split twin-leg tower rising from a fingerprint-patterned base/water feature; "
            "hollow central void reduces wind load while perimeter steel/composite diagrid carries lateral and gravity loads."
        ),
    },
    "04-one-world-trade-center": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Al-Kodmany (2015)"],
        "tier_grade": "A",
        "typology": "Hybrid Reinforced Concrete Core + Perimeter Steel Moment Frame",
        "notes": (
            "541.3m architectural (417m roof, 200x200 ft / 61x61m base matching original WTC footprint). "
            "Square base transitions via 8 alternating isosceles triangles (chamfered corners) to a 45-deg rotated square roof parapet. "
            "High-strength RC core (up to 14,000 psi / ~96 MPa) paired with redundant perimeter steel moment frame; full floor-to-floor (13 ft 4 in / ~4.06m, module ~5 ft / 1.52m) laminated glass curtain wall."
        ),
    },
    "05-tianjin-ctf-finance-centre": {
        "sources": ["SOM.com", "CTBUH", "Ali & Moon (2018)", "OpenAlex (2023)"],
        "tier_grade": "A",
        "typology": "Composite Core + 8 Sloping CFT Megacolumns + Outrigger/Belt Trusses + Steel Plate Shear Walls",
        "notes": (
            "530m, 97 floors. Gently undulating tapered profile developed across 18 wind-tunnel iterations; "
            "corners rounded and hips curved to disrupt vortex shedding without requiring auxiliary TMD. "
            "Lower office plates ~3,800 m2 tapering up to serviced apartments and hotel. Sloping composite columns connect to concrete core via multi-story outriggers and open-lattice aerodynamic crown."
        ),
    },
    "06-greenland-jinmao-international-financial-center": {
        "sources": ["CTBUH", "SOM.com", "ArchDaily"],
        "tier_grade": "B",
        "typology": "Composite Core + Outrigger Trusses + Concrete-Encased Perimeter Megaframe",
        "notes": (
            "499.8m, 102 floors under construction in Nanjing Jiangbei New Area (completion ~2028). "
            "Square-derived chamfered/stepped massing inspired by Nanjing's historic stone city walls and gates; composite core + outriggers + perimeter megacolumns handle high seismic and wind loads."
        ),
    },
    "07-china-international-silk-road-center": {
        "sources": ["CTBUH", "Wikipedia", "Trade Tech"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Megaframe with Outrigger Trusses",
        "notes": (
            "498m, 101 floors (revised from 501m to comply with China's 500m cap; currently on hold). "
            "Tapered rectangular/chamfered massing inspired by Xi'an Silk Road / Big Wild Goose Pagoda proportions; composite concrete core with steel/composite perimeter frame."
        ),
    },
    "08-175-park-avenue": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Dezeen / WSP"],
        "tier_grade": "B",
        "typology": "External V-Shaped Steel Lattice / Bundled-Column Perimeter Frame + Core",
        "notes": (
            "481.5m (1,580 ft), 83 floors proposed over Grand Central Terminal rail tracks. "
            "Columns bundle into concentrated V-lattice touch-down nodes at the inverted-taper base to thread between subterranean Metro-North tracks, widening sidewalks and creating landscaped setback terraces above."
        ),
    },
    "09-suzhou-csc-fortune-center": {
        "sources": ["SOM.com", "CTBUH", "MDPI"],
        "tier_grade": "B",
        "typology": "Composite Core + Outrigger System + Triple-Volume Bundled Megaframe",
        "notes": (
            "460m, 100 floors under construction in Suzhou (2028). Three slender bundled volumes connected by skybridges; "
            "composite core-and-outrigger system with megaframe on deep pile-raft foundation, targeting low embodied carbon through structural weight optimization."
        ),
    },
    "10-zifeng-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Reinforced Concrete Core + Steel Outriggers & Belt Trusses + Perimeter Megacolumns",
        "notes": (
            "450m, 66 floors (450m architectural, ~316.5m top occupied floor). Triangular plan with stepped setbacks separating office, hotel, and observatory zones; "
            "faceted crystalline diagonal shading curtain wall and triangular massing reduce cross-wind vortex shedding."
        ),
    },
    "11-willis-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Ali & Moon (2018)", "Sev & Ozgen (2009)"],
        "tier_grade": "A",
        "typology": "Bundled Tube (9 Square Steel Framed Tubes, 75x75 ft Modules)",
        "notes": (
            "442.1m architectural (527m tip), 108 floors, completed 1974 by Bruce Graham & Fazlur Khan. "
            "3x3 matrix of 75x75 ft (22.9m) steel framed tubes (225x225 ft / 68.6m base) with perimeter columns at 15 ft (4.57m) OC. "
            "Tubes step back at floors 50, 66, 90, and 108, disrupting wind vortices while reducing structural steel to ~33 psf (vs ~50 psf in conventional moment frames)."
        ),
    },
    "12-one-bangkok-o4h4": {
        "sources": ["SOM.com", "CTBUH", "One Bangkok"],
        "tier_grade": "B",
        "typology": "Composite Core-and-Outrigger System",
        "notes": (
            "436.1m, 92 floors (Signature Tower of SOM's One Bangkok masterplan; currently on hold). "
            "Stepped/tapered composite tower engineered for tropical typhoon wind loads, Bangkok soft-clay deep piling, and district-cooled sustainability."
        ),
    },
    "13-greenland-shandong-international-financial-center": {
        "sources": ["SOM.com", "CTBUH", "ArchDaily"],
        "tier_grade": "B",
        "typology": "Composite Core + Outrigger Trusses + Perimeter Megaframe",
        "notes": (
            "428.0m, 88 floors completed 2026 in Jinan. Crystalline faceted tapering massing with stepped east-west setbacks echoing Mount Tai; "
            "composite core, outriggers, and perimeter megaframe resist lateral wind and seismic loads."
        ),
    },
    "14-trump-international-hotel-and-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Buildings (2012)"],
        "tier_grade": "A",
        "typology": "All-Concrete Core + Outrigger Walls & Belt Walls",
        "notes": (
            "423.2m, 98 floors completed 2009 in Chicago. Pure high-strength cast-in-place concrete (up to 12,000-16,000 psi); "
            "three major setbacks at floors 16, 29, 51 align with adjacent Chicago skyline heights and break up vortex shedding without an auxiliary TMD. "
            "Rounded/filleted corners + curtain wall with stainless steel fins."
        ),
    },
    "15-jin-mao-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Sev & Ozgen (2009)", "Ali & Moon (2018)"],
        "tier_grade": "A",
        "typology": "Octagonal RC Core + 8 Composite Supercolumns + Steel Outrigger Trusses",
        "notes": (
            "420.5m, 88 floors completed 1999 in Shanghai. Proportionally governed by number 8 (13 setbacks in pagoda rhythm). "
            "Octagonal concrete shear-wall core linked via 2-story steel outrigger trusses (at mech floors 24-26, 51-53, 85-87) to 8 exterior composite supercolumns and 8 steel columns; "
            "upper 35-story hotel atrium inside hollow core; tuned damping aided by top-level pool mass."
        ),
    },
    "16-al-hamra-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Carved Flared RC Shear-Wall Core + Perimeter Moment Frame + Base Lamella",
        "notes": (
            "412.6m, 80 floors completed 2011 in Kuwait City. Quarter-circle carved out of south floor plate rotating 130 deg over height to block desert sun while opening Gulf views. "
            "80m-tall sculptural south stone-clad concrete flare walls act as structural buttresses; 24m column-free lobby supported by concrete lamella transfer ribs."
        ),
    },
    "17-lct-the-sharp-landmark-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "POSCO"],
        "tier_grade": "B",
        "typology": "Stepped Core-in-Core + Outrigger & Belt Walls (High-Strength Concrete)",
        "notes": (
            "411.6m, 101 floors completed 2019 in Busan. Coastal typhoon-resistant Y-influenced curved tapering plan paired with twin residential towers (339.1m & 333.1m); "
            "high-strength concrete core walls >1m thick with outrigger/belt walls and curved wave-unitized curtain wall."
        ),
    },
    "18-ningbo-center-tower-1": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Hybrid RC Core + Perimeter Frame with Base Diagonal Columns",
        "notes": (
            "409.0m, 80 floors completed 2025 (tallest in Zhejiang). Lotus-inspired scalloped tapering profile; "
            "diagonal perimeter columns at lower levels stiffen the frame, eliminate interior office columns, and reduce core tension as floor plates taper upward into hotel tiers."
        ),
    },
    "19-cofco-landmark-tower": {
        "sources": ["CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Outrigger Megaframe (Proposed)",
        "notes": "390.0m, 76 floors proposed in Tianjin (mixed-use Residential/Hotel/Office); CTBUH credits SOM as Design Architect.",
    },
    "20-lucheng-square": {
        "sources": ["SOM.com", "CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame with Porous Aerodynamic Crown",
        "notes": (
            "388.8m, 79 floors structurally topped out in Wenzhou (2028). Features 'Eye of Ou River' porous sloping crown portal to bleed upper-level wind vortices; "
            "east-west facades carry vertical steel shading fins while north-south elevations feature textured woven glazing."
        ),
    },
    "21-shum-yip-upperhills-tower-1": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "ResearchGate"],
        "tier_grade": "A",
        "typology": "Ladder-Core System (RC Core + 8 Mega-Columns + Floor-by-Floor Composite Coupling Rungs)",
        "notes": (
            "388.1m, 80 floors completed 2020 in Shenzhen. Slender ~9.5:1 aspect ratio solved with SOM's patented Ladder-Core: "
            "8 perimeter megacolumns tie to the central core at every floor via composite coupling beams (no obstructive discrete outrigger floors needed), "
            "achieving 28.5m balanced column-free spans and high seismic ductility."
        ),
    },
    "22-guohua-financial-center-tower-1": {
        "sources": ["CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame (Proposed)",
        "notes": "388.0m, 67 floors proposed in Wuhan (Hotel/Office); CTBUH credits SOM as Design Architect.",
    },
    "23-guiyang-world-trade-center-landmark-tower": {
        "sources": ["SOM.com", "CTBUH"],
        "tier_grade": "B",
        "typology": "Tapered Diagonal Braced Tube / Stepped Superframe Hybrid",
        "notes": (
            "380.0m, 92 floors on hold in Guiyang. Combines Fazlur Khan's tapered braced tube and stepped superframe geometry anchored into a 21-building hillside riverfront masterplan."
        ),
    },
    "24-guangdong-business-center": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Offset Steel-Gravity Core + Eccentrically Braced Frame (EBF) + 3-Side Mega-Braced Frame",
        "notes": (
            "375.5m, 60 floors completed 2025 in Guangzhou. West-side offset core opens huge uninterrupted eastern office plates; "
            "perimeter mega-braced frame on 3 sides + steel EBF links balance torsional eccentricity under typhoon wind loads."
        ),
    },
    "25-transit-terminal-tower": {
        "sources": ["SOM.com", "CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Transfer Frame over Rail Yard (Proposed)",
        "notes": (
            "365.8m, 85 floors proposed as centerpiece of SOM's Philadelphia 30th Street Station District masterplan; "
            "engineered to span active passenger rail tracks."
        ),
    },
    "26-taipei-twins-stars-tower-d1": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite CFT Shear Walls + Outriggers + EBF + Tuned Sloshing Damper (TSD)",
        "notes": (
            "360.0m, 70 floors under construction in Taipei (2027). Elliptical-tapering profile engineered for extreme typhoon & seismic zones; "
            "composite CFT walls, longitudinal EBFs, outriggers, Tuned Sloshing Damper, and long-span transfer over active MRT/rail station."
        ),
    },
    "27-greenland-group-suzhou-center": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Dezeen"],
        "tier_grade": "B",
        "typology": "Composite Core (Split-Core Upper Atrium) + Outrigger System",
        "notes": (
            "358.0m, 77 floors on hold in Wujiang, Suzhou. Aerodynamically sculpted tapering tower featuring a 30-story operable-window central atrium ('lung') "
            "driving stack-effect natural ventilation and daylighting."
        ),
    },
    "28-naga-3-tower-a": {
        "sources": ["CTBUH", "Wikipedia", "Khmer Times"],
        "tier_grade": "B",
        "typology": "Reinforced Concrete Shear-Wall Core + Podium Transfer",
        "notes": "358.0m, 75 floors on hold in Phnom Penh (Hotel/Casino); CTBUH credits SOM as Design Architect.",
    },
    "29-guohong-center": {
        "sources": ["CTBUH", "SOM.com"],
        "tier_grade": "B",
        "typology": "Composite CFST Megacolumns + Reinforced Concrete Core",
        "notes": (
            "356.0m, 71 floors under construction in Wenzhou (2028). Streamlined tapering envelope inspired by Oujiang river/mountain topography; "
            "CFST perimeter columns + central RC core."
        ),
    },
    "30-oko-residential-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "High-Strength Reinforced Concrete Core + Perimeter Frame",
        "notes": (
            "354.2m, 90 floors completed 2015 in Moscow-City. Crystalline faceted massing & unitized curtain wall with angled glazing strips for daylight redirection and natural ventilation slots."
        ),
    },
    "31-875-north-michigan-avenue": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Ali & Moon (2018)"],
        "tier_grade": "A",
        "typology": "Trussed / Braced Steel Tube (Exterior X-Bracing)",
        "notes": (
            "343.7m architectural (456.9m tip), 100 floors completed 1969 by Bruce Graham & Fazlur Khan. "
            "Tapered rectangular profile narrows upward from large commercial base to smaller residential upper floors; "
            "5 tiers of exterior steel X-bracing transfer gravity & lateral loads axially across the perimeter, cutting steel consumption to ~29.7 psf."
        ),
    },
    "32-lct-the-sharp-residential-tower-a": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "High-Strength Concrete Shear-Wall Core + Outrigger/Belt Walls",
        "notes": "339.1m, 85 floors completed 2019 in Busan; part of SOM's 3-tower LCT coastal typhoon-engineered beachfront complex.",
    },
    "33-tianjin-modern-city-office-tower": {
        "sources": ["CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Megaframe (CFST Megacolumns + Outrigger/Belt Trusses) + RC Core",
        "notes": "338.0m, 72 floors completed 2016 in Tianjin; central RC core wall coupled to composite perimeter megaframe via belt and outrigger trusses.",
    },
    "34-tianjin-world-financial-center": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Concrete-Filled Steel Tube (CFT) Perimeter Frame + Steel Plate Shear Walls (SPSW)",
        "notes": (
            "336.9m, 75 floors completed 2011 in Tianjin (Jin Tower). Adapts local Tianjin shipbuilding technology into prefabricated steel plate shear walls; "
            "entasis-curved origami-pleated glass facade tapers gracefully with height."
        ),
    },
    "35-lct-the-sharp-residential-tower-b": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "High-Strength Concrete Shear-Wall Core + Outrigger/Belt Walls",
        "notes": "333.1m, 85 floors completed 2019 in Busan; third supertall residential tower in SOM's LCT The Sharp complex.",
    },
    "36-china-world-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Concrete Core + Composite Moment Frame & Outriggers",
        "notes": (
            "330.0m, 74 floors completed 2010 in Beijing CBD. Folded, tapered bamboo-inspired curtain wall reduces wind vortices and seismic drift; "
            "composite core-and-frame structure."
        ),
    },
    "37-hon-kwok-city-center": {
        "sources": ["Wikipedia", "CTBUH"],
        "tier_grade": "C",
        "typology": "Composite Core + Perimeter Frame",
        "notes": "329.4m, 80 floors completed 2017 in Shenzhen. Attributed to SOM on Wikipedia/SkyscraperPage (CTBUH lists local Architect of Record Shenzhen Fangjia).",
    },
    "38-qingdao-landmark-tower-1": {
        "sources": ["CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Core + Outrigger Frame",
        "notes": "328.6m, 71 floors architecturally topped out in Qingdao (2026); mixed-use Hotel/Office supertall credited to SOM on CTBUH.",
    },
    "39-goldfinger-tower-a": {
        "sources": ["CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame",
        "notes": "320.0m, 61 floors structurally topped out at Hangzhou West Railway Station South District (Cloud Gate Tower A, 2027); CTBUH credits SOM as Design Architect.",
    },
    "40-sinar-mas-center-1": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame",
        "notes": (
            "320.0m, 65 floors completed 2017 on Shanghai North Bund (White Magnolia Plaza). "
            "Sculpted curving lotus-petal plan with integrated perforated metal sunshades and light shelves."
        ),
    },
    "41-zhongtian-future-ark-city-window-office": {
        "sources": ["SOM.com", "CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame",
        "notes": "314.0m, 58 floors on hold in Guiyang; anchor commercial tower within SOM's Zhongtian Future Ark masterplan.",
    },
    "42-citic-financial-center-tower-1": {
        "sources": ["SOM.com", "CTBUH"],
        "tier_grade": "B",
        "typology": "Load-Responsive Exoskeleton Truss with Patented Ductile Steel Seismic Links",
        "notes": (
            "312.0m structurally topped out in Shenzhen Bay (2026). External bracing geometry morphs continuously from base to top to match demand; "
            "uses SOM-patented replaceable ductile steel links as seismic energy-dissipating fuses."
        ),
    },
    "43-poly-pazhou-c2": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite / Reinforced Concrete Core + Perimeter Frame",
        "notes": (
            "311.0m, 65 floors completed 2017 in Guangzhou Pazhou Island. Faceted curtain wall with perforated metal sunshades and recessed spandrels tuned for subtropical solar control."
        ),
    },
    "44-pearl-river-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "OpenAlex (2008/2014)"],
        "tier_grade": "A",
        "typology": "Composite Steel-Concrete Outrigger Frame with Twin Aerodynamic Wind Portals",
        "notes": (
            "309.6m, 71 floors completed 2013 in Guangzhou. Sculpted concave south facade channels prevailing wind into 4 elliptical openings at mechanical floors 24 & 48, "
            "powering vertical-axis wind turbines while cutting perpendicular wind pressure. Features double-skin facade with automated blinds, chilled ceilings, and integrated PV."
        ),
    },
    "45-chengdu-poly-international-plaza": {
        "sources": ["CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame (On Hold)",
        "notes": "309.0m, 56 floors on hold in Chengdu (Hotel/Office); CTBUH credits SOM as Design & Structural Engineer.",
    },
    "46-the-franklin-north-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Composite Core + Steel Perimeter Frame with Stepped Setbacks (AT&T Corporate Center)",
        "notes": (
            "306.9m architectural (271m roof + twin spires), 60 floors completed 1989 in Chicago (Adrian Smith / SOM). "
            "Granite-and-glass clad stepped setbacks at floors 15, 30, 45 express classic verticality while transferring loads cleanly through composite perimeter framing."
        ),
    },
    "47-cayan-tower": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Reinforced Concrete Circular Core + Rotating Perimeter Frame (90-Deg Helical Twist)",
        "notes": (
            "306.4m, 73 floors completed 2013 in Dubai (formerly Infinity Tower). Each floor plate is identical and rotates 1.2 degrees around a central cylindrical concrete core "
            "to achieve a 90-deg helical twist over height, disrupting vortex shedding without sacrificing repetitive floor-plate construction; deep titanium-colored metal sunshade panels."
        ),
    },
    "48-35-hudson-yards": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "ArchDaily"],
        "tier_grade": "B",
        "typology": "High-Strength Reinforced Concrete Core with Perimeter Buttress Walls over Rail Yard",
        "notes": (
            "304.8m, 72 floors completed 2019 in NYC. Stepped limestone-and-glass tower (Bavarian Jura limestone fins + IGUs) "
            "using concrete buttress walls to transfer eccentric loads over active West Side rail yard tracks."
        ),
    },
    "49-greenland-hangzhou-century-center-south-tower": {
        "sources": ["SOM.com", "CTBUH", "Structure Mag", "Wikipedia"],
        "tier_grade": "B",
        "typology": "8 Outward-Sloping Corner Megacolumns + RC Core + Vierendeel Transfer Truss + Skybridge",
        "notes": (
            "303.7m, 64 floors completed 2023 in Hangzhou. Twin towers linked at mid-height by a suspended steel arch/skybridge (H-shaped gateway); "
            "core transitions from elongated octagon to rectangle by floor 44, while branching perimeter columns maintain uniform curtain wall bays."
        ),
    },
    "50-one-manhattan-west": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Central RC Core + Perimeter Steel Moment Frame Funneling onto Core over Rail Tracks",
        "notes": (
            "303.6m, 67 floors completed 2019 in NYC. Built over active Penn Station tracks: perimeter steel columns slope inward at the base to transfer loads into the central concrete core, "
            "creating a dramatic column-free lobby and curved-corner glass facade."
        ),
    },
    "51-greenland-hangzhou-century-center-north-tower": {
        "sources": ["SOM.com", "CTBUH", "Structure Mag", "Wikipedia"],
        "tier_grade": "B",
        "typology": "8 Outward-Sloping Corner Megacolumns + RC Core + Vierendeel Transfer Truss + Skybridge",
        "notes": "303.3m, 64 floors completed 2023 in Hangzhou; twin counterpart to South Tower linked via mid-level skybridge.",
    },
    "52-greenland-puli-center": {
        "sources": ["CTBUH", "Wikipedia", "KONE"],
        "tier_grade": "B",
        "typology": "Triangular Reinforced Concrete Core + Perimeter Frame",
        "notes": (
            "303.0m, 61 floors completed 2014 in Jinan. Triangular-plan tower wrapped in full-height undulating vertical aluminum shading fins inspired by Jinan's artesian springs."
        ),
    },
    "53-jiangxi-nanchang-greenland-central-plaza-parcel": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame with 45-Deg Planar Morphing",
        "notes": (
            "303.0m, 59 floors completed 2015 in Nanchang (Parcel A twin). Square footprint at base gradually rotates 45 degrees at the crown using cold-bent warped curtain wall glass."
        ),
    },
    "54-jiangxi-nanchang-greenland-central-plaza-parcel": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame with 45-Deg Planar Morphing",
        "notes": "303.0m, 59 floors completed 2015 in Nanchang (Parcel B twin, 100m apart from Parcel A).",
    },
    "55-1000-louisiana": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia"],
        "tier_grade": "A",
        "typology": "Steel Framed Tube with Faceted/Folded Corners (Wells Fargo Plaza)",
        "notes": (
            "302.4m, 71 floors completed 1983 in Houston (Richard Keating / SOM). "
            "Four folded corners and sloped setbacks create faceted plan geometry reducing hurricane wind loads; served by double-decker elevators and 2 sky lobbies."
        ),
    },
    "56-goldfinger-tower-b": {
        "sources": ["CTBUH"],
        "tier_grade": "B",
        "typology": "Composite Core + Perimeter Frame",
        "notes": "300.0m, 68 floors structurally topped out at Hangzhou West Railway Station South District (Cloud Gate Tower B, 2027); CTBUH credits SOM as Design Architect.",
    },
    "57-8-shenton-way-redevelopment": {
        "sources": ["SOM.com", "CTBUH", "Wikipedia", "Dezeen"],
        "tier_grade": "B",
        "typology": "Low-Carbon Composite Core + Reused Substructure + Stepped Bamboo-Cluster Massing",
        "notes": (
            "299.7m CTBUH / 305.0m SOM, 63 floors under construction in Singapore (2028). "
            "Reuses existing AXA Tower substructure/piles to slash embodied carbon; stepped biophilic sky terraces inspired by bamboo groves."
        ),
    },
}


def find_note(slug: str) -> dict:
    if slug in TECH_NOTES:
        return TECH_NOTES[slug]
    for k, v in TECH_NOTES.items():
        if slug.startswith(k[:28]):
            return v
    return {"sources": ["CTBUH"], "tier_grade": "B", "typology": "Composite Core + Perimeter Frame", "notes": "CTBUH-verified SOM Design Architect project."}


def main():
    with open(ENRICHED_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    valid_slugs = {r["slug"] for r in records}
    unused = set(TECH_NOTES.keys()) - valid_slugs
    assert not unused, f"Unmatched TECH_NOTES keys: {sorted(unused)}"
    assert len(TECH_NOTES) == len(records), f"TECH_NOTES count {len(TECH_NOTES)} != {len(records)}"

    coverage = {}
    for rec in records:
        slug = rec["slug"]
        tn = find_note(slug)
        wiki_p = os.path.join(WIKI_DIR, f"{slug}_wiki.md")
        has_wiki = os.path.exists(wiki_p) and os.path.getsize(wiki_p) > 200
        wiki_chars = os.path.getsize(wiki_p) if has_wiki else 0

        mono_p = os.path.join(MONO_DIR, f"{slug}.md")
        with open(mono_p, "w", encoding="utf-8") as f:
            f.write(f"# {rec['name']}\n\n")
            f.write(f"- **ID / Slug:** `{rec['id']:02d}` / `{slug}` (Tier: `{rec['tier']}`)\n")
            f.write(f"- **Location:** {rec['city']}, {rec['country']}\n")
            f.write(f"- **Status:** {rec['status']} (Completion: {rec.get('completion_year') or 'TBD'})\n")
            f.write(f"- **Height (Architectural / Tip / Occupied):** {rec['height_architectural_m']} m / {rec.get('height_tip_m')} m / {rec.get('height_occupied_m')} m\n")
            f.write(f"- **Floors (Above / Below):** {rec.get('floors_above')} / {rec.get('floors_below')}\n")
            f.write(f"- **Tower GFA / Dev GFA:** {rec.get('tower_gfa_m2')} m2 / {rec.get('development_gfa_m2')} m2\n")
            f.write(f"- **Elevators / Speed:** {rec.get('num_elevators')} / {rec.get('top_elevator_speed_ms')} m/s\n")
            f.write(f"- **Structural Material:** {rec.get('structural_material')}\n")
            f.write(f"- **Functions:** {rec.get('functions')}\n")
            f.write(f"- **CTBUH URL:** {rec['ctbuh_url']}\n")
            if rec.get("source_note"):
                f.write(f"- **Note:** {rec['source_note']}\n")
            f.write(f"\n## Engineering & Architectural Synthesis (Evidence Grade: {tn['tier_grade']})\n")
            f.write(f"- **Primary Structural Typology:** {tn['typology']}\n")
            f.write(f"- **Sources:** {', '.join(tn['sources'])}\n\n")
            f.write(tn["notes"] + "\n\n")
            if rec.get("structural_details"):
                f.write("## CTBUH Structural Details\n")
                for zone, det in rec["structural_details"].items():
                    f.write(f"- **{zone}:** {det}\n")
                f.write("\n")
            if rec.get("companies_involved"):
                f.write("## Companies Involved (CTBUH)\n")
                for role, comp in rec["companies_involved"].items():
                    f.write(f"- **{role}:** {comp}\n")
                f.write("\n")
            if has_wiki:
                wtxt = open(wiki_p, encoding="utf-8", errors="ignore").read()
                f.write("## Wikipedia Technical Reference Excerpt\n\n")
                f.write(wtxt[:4000] + ("\n\n...[truncated; see editorial_tech wiki file]..." if len(wtxt) > 4000 else ""))
                f.write("\n")

        coverage[slug] = {
            "id": rec["id"],
            "name": rec["name"],
            "tier": rec["tier"],
            "ctbuh_ok": rec.get("ctbuh_fetch_status") == "ok",
            "has_wiki": has_wiki,
            "wiki_chars": wiki_chars,
            "has_tech_synthesis": True,
            "evidence_grade": tn["tier_grade"],
            "monograph_file": f"02_raw_sources/som_monographs/{slug}.md",
        }

    with open(COVERAGE_JSON, "w", encoding="utf-8") as f:
        json.dump(coverage, f, ensure_ascii=False, indent=2)

    print(f"Compiled {len(coverage)}/57 dossiers and wrote coverage_status.json")
    print("Wiki coverage:", sum(1 for v in coverage.values() if v["has_wiki"]), "/ 57")
    print("CTBUH coverage:", sum(1 for v in coverage.values() if v["ctbuh_ok"]), "/ 57")


if __name__ == "__main__":
    main()
