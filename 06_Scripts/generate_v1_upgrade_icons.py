"""
Generate 7 cohesive 128x128 & 256x256 flat-vector architectural UI icons for
Xiamen University v1.0.0 Upgrades (U1-U7), matching XMUQunxianHall_Icon.svg's
exact aesthetic, transparent RGBA canvas, and CS2 v1.7.0f1 TextureAssets format.

Outputs:
  - 05_UI_Localization/Icons/<Name>_Icon.svg
  - 05_UI_Localization/Icons/<Name>_Icon_128.png & _256.png
  - ImportedData/TextureAssets/<Name>_Icon_128_<cid>.png + .png.cid
  - 05_UI_Localization/Icons/v1_upgrade_icons_contact_sheet.png (QA review)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = PROJECT_ROOT / "05_UI_Localization" / "Icons"
INKSCAPE = Path(r"E:\Inkscape\bin\inkscape.com")
CS2_TEX_DIR = (
    Path(os.environ["USERPROFILE"])
    / "AppData" / "LocalLow" / "Colossal Order" / "Cities Skylines II"
    / "ImportedData" / "TextureAssets"
)

SVGS: dict[str, str] = {
    # ------------------------------------------------------------------
    # U1: XMUGatesUpgrade — Danan Classical Rose-Granite Triple-Arch Gate
    # ------------------------------------------------------------------
    "XMUGatesUpgrade": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="roseStone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D7A796"/>
      <stop offset="100%" stop-color="#B88373"/>
    </linearGradient>
    <linearGradient id="creamStone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F2EEE4"/>
      <stop offset="100%" stop-color="#D6CFC0"/>
    </linearGradient>
    <linearGradient id="plazaG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#E4E0D6"/>
      <stop offset="100%" stop-color="#C4BEB0"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="107" rx="56" ry="12.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="104.5" rx="55" ry="11.8" fill="url(#plazaG)" stroke="#9B9486" stroke-width="1.2"/>
  <!-- Road passing through main arch -->
  <path d="M46 115 L52 94 L76 94 L82 115 Z" fill="#525860"/>
  <line x1="64" y1="96" x2="64" y2="114" stroke="#E5C86B" stroke-width="1.6" stroke-dasharray="3.5,3"/>

  <!-- Left & Right Side Arch Wings -->
  <rect x="13" y="54" width="26" height="47" rx="1" fill="url(#roseStone)" stroke="#8B5E51" stroke-width="1.2"/>
  <rect x="89" y="54" width="26" height="47" rx="1" fill="url(#roseStone)" stroke="#8B5E51" stroke-width="1.2"/>
  <!-- Side Arch Cutouts -->
  <path d="M19 101 L19 77 A7 7 0 0 1 33 77 L33 101 Z" fill="#3B4954" opacity="0.88"/>
  <path d="M19 101 L19 77 A7 7 0 0 1 33 77 L33 101" fill="none" stroke="#EFECE3" stroke-width="2"/>
  <path d="M95 101 L95 77 A7 7 0 0 1 109 77 L109 101 Z" fill="#3B4954" opacity="0.88"/>
  <path d="M95 101 L95 77 A7 7 0 0 1 109 77 L109 101" fill="none" stroke="#EFECE3" stroke-width="2"/>
  <!-- Side Cornices -->
  <rect x="11" y="51" width="30" height="4.5" rx="0.8" fill="url(#creamStone)" stroke="#9A9284" stroke-width="0.9"/>
  <rect x="87" y="51" width="30" height="4.5" rx="0.8" fill="url(#creamStone)" stroke="#9A9284" stroke-width="0.9"/>

  <!-- Central Grand Arch Block -->
  <rect x="37" y="42" width="54" height="59" rx="1" fill="url(#roseStone)" stroke="#8B5E51" stroke-width="1.3"/>
  <!-- Central Archway Cutout -->
  <path d="M48 101 L48 73 A16 16 0 0 1 80 73 L80 101 Z" fill="#6D7A84" opacity="0.35"/>
  <path d="M48 101 L48 73 A16 16 0 0 1 80 73 L80 101" fill="none" stroke="#F4F0E6" stroke-width="2.6"/>
  <!-- Keystone -->
  <rect x="61.5" y="53.5" width="5" height="6.5" rx="0.6" fill="#F4F0E6" stroke="#9A9284" stroke-width="0.7"/>

  <!-- 4 Classical Paired Granite Columns -->
  <g fill="url(#creamStone)" stroke="#9B9385" stroke-width="0.8">
    <rect x="38.5" y="46" width="4.2" height="55" rx="0.6"/>
    <rect x="43.8" y="46" width="4.2" height="55" rx="0.6"/>
    <rect x="80.0" y="46" width="4.2" height="55" rx="0.6"/>
    <rect x="85.3" y="46" width="4.2" height="55" rx="0.6"/>
  </g>
  <!-- Main Entablature Cornice -->
  <rect x="33" y="40" width="62" height="5.5" rx="1" fill="url(#creamStone)" stroke="#8E8678" stroke-width="1"/>

  <!-- Stepped Rose-Granite Pediment Gable -->
  <path d="M41 40 L41 30 L49 30 L49 23 L64 14.5 L79 23 L79 30 L87 30 L87 40 Z" fill="url(#roseStone)" stroke="#8B5E51" stroke-width="1.2"/>
  <path d="M40 30 L49 30 L49 23 L64 14.5 L79 23 L79 30 L88 30" fill="none" stroke="#F6F2E8" stroke-width="2.2" stroke-linejoin="round"/>
  <!-- Golden "廈門大學" Calligraphy Plaque -->
  <rect x="47" y="30.5" width="34" height="7.5" rx="1" fill="#A56F5F" stroke="#F2EEE4" stroke-width="0.9"/>
  <g fill="#F4C752">
    <rect x="51" y="32.5" width="4.5" height="3.6" rx="0.6"/>
    <rect x="58" y="32.5" width="4.5" height="3.6" rx="0.6"/>
    <rect x="65.5" y="32.5" width="4.5" height="3.6" rx="0.6"/>
    <rect x="72.5" y="32.5" width="4.5" height="3.6" rx="0.6"/>
  </g>
</svg>""",

    # ------------------------------------------------------------------
    # U2: XMUSongenCluster — 21-Story Songen Tower + Wings + Furong Lake
    # ------------------------------------------------------------------
    "XMUSongenCluster": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="lakeG" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#298284"/>
      <stop offset="55%" stop-color="#1D676A"/>
      <stop offset="100%" stop-color="#154F52"/>
    </linearGradient>
    <linearGradient id="tileOrange" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DF6A45"/>
      <stop offset="100%" stop-color="#B94B2B"/>
    </linearGradient>
    <linearGradient id="creamG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F3F0E8"/>
      <stop offset="100%" stop-color="#D7D2C6"/>
    </linearGradient>
    <linearGradient id="glassTeal" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4FA7AB"/>
      <stop offset="100%" stop-color="#286D73"/>
    </linearGradient>
  </defs>
  <!-- Furong Lake foreground oval -->
  <ellipse cx="64" cy="107" rx="57" ry="13.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="104.5" rx="56" ry="12.5" fill="#DDD8CD" stroke="#9B9588" stroke-width="1.2"/>
  <ellipse cx="64" cy="105" rx="51" ry="9.6" fill="url(#lakeG)"/>
  <!-- Lake subtle ripples -->
  <path d="M28 104 Q44 102 60 104 M72 107 Q88 105 102 107" fill="none" stroke="#7CCAC8" stroke-width="1.2" opacity="0.55" stroke-linecap="round"/>

  <!-- Left & Right Jiageng Wing Halls -->
  <rect x="11" y="69" width="28" height="27" rx="1" fill="url(#creamG)" stroke="#9C9689" stroke-width="1"/>
  <rect x="89" y="69" width="28" height="27" rx="1" fill="url(#creamG)" stroke="#9C9689" stroke-width="1"/>
  <rect x="15" y="74" width="20" height="14" rx="0.8" fill="url(#glassTeal)"/>
  <rect x="93" y="74" width="20" height="14" rx="0.8" fill="url(#glassTeal)"/>
  <path d="M8 70 L16 61 L34 61 L42 70 Z" fill="url(#tileOrange)" stroke="#88311B" stroke-width="1"/>
  <path d="M86 70 L94 61 L112 61 L120 70 Z" fill="url(#tileOrange)" stroke="#88311B" stroke-width="1"/>
  <!-- Connecting Cloisters -->
  <rect x="37" y="83" width="11" height="13" fill="url(#creamG)" stroke="#9C9689" stroke-width="0.9"/>
  <rect x="80" y="83" width="11" height="13" fill="url(#creamG)" stroke="#9C9689" stroke-width="0.9"/>
  <rect x="37" y="80" width="11" height="3.5" fill="url(#tileOrange)"/>
  <rect x="80" y="80" width="11" height="3.5" fill="url(#tileOrange)"/>

  <!-- 21-Story Songen Central Tower -->
  <rect x="46" y="34" width="36" height="63" rx="1.2" fill="url(#creamG)" stroke="#928C80" stroke-width="1.2"/>
  <!-- Grey Granite Podium -->
  <rect x="45" y="84" width="38" height="13" fill="#B5B5B2" stroke="#858582" stroke-width="1"/>
  <!-- Monumental Maroon Portal & Mint Canopy -->
  <rect x="54" y="85.5" width="20" height="11.5" rx="0.8" fill="#9A4136" stroke="#6E2921" stroke-width="0.9"/>
  <path d="M57 97 L57 92 A7 4.5 0 0 1 71 92 L71 97 Z" fill="#6BB683"/>
  <!-- Recessed Teal Curtain Grid on Tower Shaft -->
  <rect x="52.5" y="42" width="23" height="38" rx="0.8" fill="url(#glassTeal)" stroke="#4B666B" stroke-width="0.8"/>
  <g stroke="#E9E6DD" stroke-width="1.1">
    <line x1="58.2" y1="42" x2="58.2" y2="80"/>
    <line x1="64.0" y1="42" x2="64.0" y2="80"/>
    <line x1="69.8" y1="42" x2="69.8" y2="80"/>
    <line x1="52.5" y1="51" x2="75.5" y2="51"/>
    <line x1="52.5" y1="60" x2="75.5" y2="60"/>
    <line x1="52.5" y1="69" x2="75.5" y2="69"/>
  </g>
  <!-- Stepped Crown + Semicircular Cathedral Window -->
  <rect x="48" y="25" width="32" height="10" rx="0.8" fill="url(#creamG)" stroke="#928C80" stroke-width="1"/>
  <path d="M56 34.5 L56 31 A8 6 0 0 1 72 31 L72 34.5 Z" fill="url(#glassTeal)"/>
  <!-- Flared Terracotta Pyramidal Roof + White Swallowtail Ridge + Spire -->
  <path d="M43 26.5 Q51 22 54 14.5 L74 14.5 Q77 22 85 26.5 Z" fill="url(#tileOrange)" stroke="#88311B" stroke-width="1.1"/>
  <path d="M50 11.5 Q56 15.5 64 14.5 Q72 15.5 78 11.5" fill="none" stroke="#FAF8F2" stroke-width="2.2" stroke-linecap="round"/>
  <line x1="64" y1="14.5" x2="64" y2="6.5" stroke="#C5CDD4" stroke-width="1.8" stroke-linecap="round"/>
</svg>""",

    # ------------------------------------------------------------------
    # U3: XMUSportsComplex — Sky-Blue Yanwu Track + Grandstand + Mingpei
    # ------------------------------------------------------------------
    "XMUSportsComplex": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="trackBlue" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#3A8EC9"/>
      <stop offset="100%" stop-color="#22689E"/>
    </linearGradient>
    <linearGradient id="pitchGreen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#55AE3C"/>
      <stop offset="100%" stop-color="#357D28"/>
    </linearGradient>
    <linearGradient id="bronzeArch" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#B25144"/>
      <stop offset="100%" stop-color="#7E332B"/>
    </linearGradient>
    <linearGradient id="crimsonHip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D9493E"/>
      <stop offset="100%" stop-color="#A62D25"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="104" rx="57" ry="15" fill="#0B161B" opacity="0.28"/>
  <!-- Upper Background: Mingpei Crimson Hip Roof (left) & Wang Qingming White Canopy (right) -->
  <g transform="translate(0,-4)">
    <!-- Mingpei Gym -->
    <rect x="14" y="42" width="36" height="18" rx="1" fill="#ECEAE2" stroke="#9A968D" stroke-width="1"/>
    <path d="M10 43 L25 27 L41 27 L54 43 Z" fill="url(#crimsonHip)" stroke="#7A1D17" stroke-width="1.1"/>
    <!-- Wang Qingming Natatorium + Sail Canopy -->
    <rect x="74" y="40" width="40" height="20" rx="1" fill="#C46B5A" stroke="#8A4235" stroke-width="1"/>
    <rect x="78" y="43" width="32" height="8" rx="1" fill="#2CB5E4"/>
    <path d="M72 39 Q94 24 116 39 Q94 34 72 39 Z" fill="#F6F9FC" stroke="#B6C0CA" stroke-width="1.1"/>
    <line x1="76" y1="40" x2="76" y2="23" stroke="#E2E8EE" stroke-width="1.8" stroke-linecap="round"/>
    <line x1="112" y1="40" x2="112" y2="23" stroke="#E2E8EE" stroke-width="1.8" stroke-linecap="round"/>
  </g>

  <!-- Iconic Curved Bronze-Red Yanwu East Grandstand -->
  <rect x="38" y="57" width="52" height="14" rx="1" fill="#E4DFD4" stroke="#9A9488" stroke-width="1"/>
  <rect x="44" y="62" width="40" height="6" fill="#2B3D4B"/>
  <path d="M32 59 Q64 44 96 59 Q64 53 32 59 Z" fill="url(#bronzeArch)" stroke="#5E221B" stroke-width="1.2"/>

  <!-- Foreground Hero: Yanwu Sky-Blue 8-Lane Oval Track + Emerald Pitch -->
  <rect x="10" y="67" width="108" height="44" rx="22" fill="#328B72" stroke="#8C9790" stroke-width="1.2"/>
  <rect x="14" y="70" width="100" height="38" rx="19" fill="url(#trackBlue)" stroke="#DCEBF6" stroke-width="1.4"/>
  <rect x="20" y="75" width="88" height="28" rx="14" fill="none" stroke="#DCEBF6" stroke-width="1" opacity="0.8"/>
  <rect x="25" y="79" width="78" height="20" rx="10" fill="#328B72"/>
  <!-- Mowed Emerald Soccer Pitch -->
  <rect x="35" y="79.5" width="58" height="19" rx="1" fill="url(#pitchGreen)" stroke="#EFF5EE" stroke-width="1.2"/>
  <line x1="64" y1="79.5" x2="64" y2="98.5" stroke="#EFF5EE" stroke-width="1.1"/>
  <circle cx="64" cy="89" r="4.8" fill="none" stroke="#EFF5EE" stroke-width="1.1"/>
  <rect x="35" y="84" width="7" height="10" fill="none" stroke="#EFF5EE" stroke-width="1"/>
  <rect x="86" y="84" width="7" height="10" fill="none" stroke="#EFF5EE" stroke-width="1"/>
</svg>""",

    # ------------------------------------------------------------------
    # U4: XMULibrary — Jiageng Twin Red-Tile Towers + Soaring Arched Glass Atrium
    # ------------------------------------------------------------------
    "XMULibrary": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="libBrick" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D97A64"/>
      <stop offset="100%" stop-color="#B05744"/>
    </linearGradient>
    <linearGradient id="libTile" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DC653F"/>
      <stop offset="100%" stop-color="#AD4324"/>
    </linearGradient>
    <linearGradient id="libGlass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#5DB8D1"/>
      <stop offset="100%" stop-color="#276985"/>
    </linearGradient>
    <linearGradient id="libStone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F1EDE3"/>
      <stop offset="100%" stop-color="#D3CCC0"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="106.5" rx="56" ry="12.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="104" rx="55" ry="11.8" fill="#E3DFD6" stroke="#9B9588" stroke-width="1.2"/>

  <!-- Outer Red-Brick & Granite Reading Wings -->
  <rect x="11" y="57" width="106" height="42" rx="1.2" fill="url(#libStone)" stroke="#9A9386" stroke-width="1.2"/>
  <rect x="13" y="63" width="22" height="28" fill="url(#libBrick)"/>
  <rect x="93" y="63" width="22" height="28" fill="url(#libBrick)"/>
  <!-- Wing window bands -->
  <g fill="#2E5E76">
    <rect x="16" y="67" width="16" height="5" rx="0.5"/>
    <rect x="16" y="76" width="16" height="5" rx="0.5"/>
    <rect x="16" y="85" width="16" height="5" rx="0.5"/>
    <rect x="96" y="67" width="16" height="5" rx="0.5"/>
    <rect x="96" y="76" width="16" height="5" rx="0.5"/>
    <rect x="96" y="85" width="16" height="5" rx="0.5"/>
  </g>
  <!-- Green Rooftop Garden Accent -->
  <rect x="14" y="53.5" width="100" height="4" rx="1" fill="#3B8E52"/>

  <!-- Twin Iconic Jiageng Corner Towers Flanking Central Atrium -->
  <rect x="27" y="41" width="22" height="58" rx="1" fill="url(#libStone)" stroke="#8F887B" stroke-width="1.1"/>
  <rect x="79" y="41" width="22" height="58" rx="1" fill="url(#libStone)" stroke="#8F887B" stroke-width="1.1"/>
  <g fill="#326C86">
    <rect x="31" y="48" width="14" height="7" rx="0.6"/>
    <rect x="31" y="59" width="14" height="7" rx="0.6"/>
    <rect x="31" y="70" width="14" height="7" rx="0.6"/>
    <rect x="83" y="48" width="14" height="7" rx="0.6"/>
    <rect x="83" y="59" width="14" height="7" rx="0.6"/>
    <rect x="83" y="70" width="14" height="7" rx="0.6"/>
  </g>
  <!-- Twin Terracotta Pyramidal Jiageng Roofs -->
  <path d="M22 42.5 Q31 37 38 25.5 Q45 37 54 42.5 Z" fill="url(#libTile)" stroke="#7F2C16" stroke-width="1.1"/>
  <path d="M74 42.5 Q83 37 90 25.5 Q97 37 106 42.5 Z" fill="url(#libTile)" stroke="#7F2C16" stroke-width="1.1"/>
  <path d="M32 25 Q38 28 44 25" fill="none" stroke="#F6F3EB" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M84 25 Q90 28 96 25" fill="none" stroke="#F6F3EB" stroke-width="1.8" stroke-linecap="round"/>

  <!-- Central Soaring Semicircular Arched Glass Atrium -->
  <rect x="48" y="45" width="32" height="54" fill="url(#libStone)" stroke="#8F887B" stroke-width="1.1"/>
  <path d="M51 99 L51 64 A13 13 0 0 1 77 64 L77 99 Z" fill="url(#libGlass)" stroke="#234B5E" stroke-width="1.2"/>
  <g stroke="#EBF4F8" stroke-width="1.1" opacity="0.85">
    <line x1="64" y1="51" x2="64" y2="99"/>
    <line x1="57.5" y1="53" x2="57.5" y2="99"/>
    <line x1="70.5" y1="53" x2="70.5" y2="99"/>
    <line x1="51" y1="65" x2="77" y2="65"/>
    <line x1="51" y1="77" x2="77" y2="77"/>
    <line x1="51" y1="88" x2="77" y2="88"/>
  </g>
  <!-- Library Golden Plaque + Ceremonial Steps -->
  <rect x="55" y="46.5" width="18" height="3.8" rx="0.6" fill="#E3B346"/>
  <rect x="49" y="96.5" width="30" height="4.5" rx="0.6" fill="#FAF7F0" stroke="#A69F92" stroke-width="0.8"/>
</svg>""",

    # ------------------------------------------------------------------
    # U5: XMUJiannanComplex — 3-Tier Emerald & Terracotta Jiannan Auditorium
    # ------------------------------------------------------------------
    "XMUJiannanComplex": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="jnEmerald" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#22996E"/>
      <stop offset="100%" stop-color="#0E5A40"/>
    </linearGradient>
    <linearGradient id="jnRed" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DF6A45"/>
      <stop offset="100%" stop-color="#B04425"/>
    </linearGradient>
    <linearGradient id="jnStone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F2EEE4"/>
      <stop offset="100%" stop-color="#D4CEC0"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="107" rx="56" ry="12.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="104.5" rx="55" ry="11.8" fill="#E5E1D8" stroke="#9E9789" stroke-width="1.2"/>
  <!-- Foreground Terracotta Shangxian Crescent Edge -->
  <path d="M18 106 Q64 116 110 106 Q64 111 18 106 Z" fill="#C45344" opacity="0.85"/>

  <!-- Flanking Crescent Wing Halls (Chengyi / Nanan / Nanguang) -->
  <rect x="10" y="68" width="24" height="30" rx="1" fill="url(#jnStone)" stroke="#9C9588" stroke-width="1"/>
  <rect x="94" y="68" width="24" height="30" rx="1" fill="url(#jnStone)" stroke="#9C9588" stroke-width="1"/>
  <path d="M7 69 L15 59 L31 59 L37 69 Z" fill="url(#jnRed)" stroke="#822F19" stroke-width="1"/>
  <path d="M91 69 L97 59 L113 59 L121 69 Z" fill="url(#jnRed)" stroke="#822F19" stroke-width="1"/>
  <g fill="#5B2020">
    <rect x="14" y="84" width="4.5" height="14" rx="2"/>
    <rect x="21" y="84" width="4.5" height="14" rx="2"/>
    <rect x="102.5" y="84" width="4.5" height="14" rx="2"/>
    <rect x="109.5" y="84" width="4.5" height="14" rx="2"/>
  </g>

  <!-- Central Grand Jiannan Auditorium Facade -->
  <rect x="33" y="55" width="62" height="44" rx="1" fill="url(#jnStone)" stroke="#968F82" stroke-width="1.2"/>
  <!-- 5 Classical Entrance Arches + Palace Lanterns -->
  <g fill="#42181A">
    <path d="M38 99 L38 80 A3.8 3.8 0 0 1 45.6 80 L45.6 99 Z"/>
    <path d="M48.5 99 L48.5 80 A3.8 3.8 0 0 1 56.1 80 L56.1 99 Z"/>
    <path d="M59.2 99 L59.2 78.5 A4.8 4.8 0 0 1 68.8 78.5 L68.8 99 Z"/>
    <path d="M71.9 99 L71.9 80 A3.8 3.8 0 0 1 79.5 80 L79.5 99 Z"/>
    <path d="M82.4 99 L82.4 80 A3.8 3.8 0 0 1 90.0 80 L90.0 99 Z"/>
  </g>
  <!-- Crimson Lanterns -->
  <g fill="#D82B2B">
    <circle cx="41.8" cy="81" r="2.1"/>
    <circle cx="52.3" cy="81" r="2.1"/>
    <circle cx="64.0" cy="79.5" r="2.4"/>
    <circle cx="75.7" cy="81" r="2.1"/>
    <circle cx="86.2" cy="81" r="2.1"/>
  </g>
  <!-- Golden Jiannan Plaque -->
  <rect x="52" y="63" width="24" height="5.5" rx="0.8" fill="#8C2327" stroke="#E8BF52" stroke-width="1"/>
  <line x1="56" y1="65.8" x2="72" y2="65.8" stroke="#F4CD60" stroke-width="2" stroke-dasharray="3,2"/>

  <!-- 3-Tier Iconic Emerald-Trimmed Terracotta Swallowtail Roofs! -->
  <!-- Tier 1 Lower Skirt -->
  <path d="M24 58 Q36 53 42 46 L86 46 Q92 53 104 58 Z" fill="url(#jnRed)" stroke="#7F2C16" stroke-width="1.1"/>
  <path d="M24 58 L104 58" stroke="#18845E" stroke-width="3" stroke-linecap="round"/>
  <!-- Tier 2 Mid Clerestory + Emerald Roof -->
  <rect x="39" y="40" width="50" height="7" fill="#9E2528" stroke="#6B1618" stroke-width="0.9"/>
  <path d="M30 42 Q42 36 48 28 L80 28 Q86 36 98 42 Z" fill="url(#jnEmerald)" stroke="#0A4530" stroke-width="1.1"/>
  <path d="M30 42 L98 42" stroke="#E07D32" stroke-width="2.2" stroke-linecap="round"/>
  <!-- Tier 3 Upper Grand Swallowtail Crown -->
  <path d="M38 29 Q48 24 53 15.5 Q64 19.5 75 15.5 Q80 24 90 29 Z" fill="url(#jnRed)" stroke="#7F2C16" stroke-width="1.1"/>
  <path d="M49 12.5 Q55 17 64 15.8 Q73 17 79 12.5" fill="none" stroke="#F4F8FB" stroke-width="2.3" stroke-linecap="round"/>
</svg>""",

    # ------------------------------------------------------------------
    # U6: XMUNanputuoTemple — Twin White 11-Tier Pagodas + Emerald Temple + Pond
    # ------------------------------------------------------------------
    "XMUNanputuoTemple": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="npRoof" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#289476"/>
      <stop offset="100%" stop-color="#145C49"/>
    </linearGradient>
    <linearGradient id="npPagoda" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F7F4EC"/>
      <stop offset="100%" stop-color="#D4CEC2"/>
    </linearGradient>
    <linearGradient id="npPond" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#298386"/>
      <stop offset="100%" stop-color="#175256"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="107" rx="56" ry="12.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="104.5" rx="55" ry="11.8" fill="#E3DFD6" stroke="#9B9588" stroke-width="1.2"/>
  <!-- Fangsheng Lotus Pond in Foreground -->
  <ellipse cx="64" cy="105" rx="44" ry="7.8" fill="url(#npPond)" stroke="#EFECE4" stroke-width="1.3"/>

  <!-- Central Grand Double-Eave Temple Hall (Tianwang / Daxiong) -->
  <rect x="41" y="64" width="46" height="30" rx="1" fill="#ECE7DC" stroke="#9A9386" stroke-width="1.1"/>
  <!-- Scarlet Columns & Dark Interior -->
  <rect x="45" y="68" width="38" height="24" fill="#4E1C1A"/>
  <g fill="#B92A26">
    <rect x="46" y="67" width="3.5" height="26"/>
    <rect x="55" y="67" width="3.5" height="26"/>
    <rect x="69.5" y="67" width="3.5" height="26"/>
    <rect x="78.5" y="67" width="3.5" height="26"/>
  </g>
  <!-- Golden Temple Plaque -->
  <rect x="57" y="67.5" width="14" height="5.5" rx="0.6" fill="#2A1D1B" stroke="#E8B848" stroke-width="1"/>
  <line x1="59.5" y1="70.2" x2="68.5" y2="70.2" stroke="#F6CE62" stroke-width="1.8"/>
  <!-- Lower Sweeping Emerald Eaves -->
  <path d="M31 67 Q44 61 48 52 L80 52 Q84 61 97 67 Z" fill="url(#npRoof)" stroke="#0D4334" stroke-width="1.1"/>
  <path d="M31 67 Q40 65 44 67 L84 67 Q88 65 97 67" fill="none" stroke="#D9623B" stroke-width="2.2" stroke-linecap="round"/>
  <!-- Upper Double-Eave Sweeping Swallowtail Roof -->
  <rect x="46" y="45" width="36" height="8" fill="#9E2522"/>
  <path d="M36 47 Q48 41 53 31 Q64 35 75 31 Q80 41 92 47 Z" fill="url(#npRoof)" stroke="#0D4334" stroke-width="1.1"/>
  <path d="M49 27.5 Q56 32.5 64 31 Q72 32.5 79 27.5" fill="none" stroke="#E66942" stroke-width="2.3" stroke-linecap="round"/>
  <circle cx="64" cy="28" r="2.4" fill="#F0C450"/>

  <!-- Twin White 11-Tier Wanshou Pagodas (Left x=22, Right x=106) -->
  <g fill="url(#npPagoda)" stroke="#9C968A" stroke-width="0.9">
    <!-- Left Pagoda -->
    <rect x="14" y="88" width="16" height="10" rx="0.8"/>
    <polygon points="15,88 29,88 27,76 17,76"/>
    <polygon points="14,76 30,76 28,67 16,67"/>
    <polygon points="15,67 29,67 27.2,58 16.8,58"/>
    <polygon points="16,58 28,58 26.4,49 17.6,49"/>
    <polygon points="17,49 27,49 25.6,40 18.4,40"/>
    <polygon points="18,40 26,40 24.8,31 19.2,31"/>
    <polygon points="19,31 25,31 22,20"/>
    <!-- Right Pagoda -->
    <rect x="98" y="88" width="16" height="10" rx="0.8"/>
    <polygon points="99,88 113,88 111,76 101,76"/>
    <polygon points="98,76 114,76 112,67 100,67"/>
    <polygon points="99,67 113,67 111.2,58 100.8,58"/>
    <polygon points="100,58 112,58 110.4,49 101.6,49"/>
    <polygon points="101,49 111,49 109.6,40 102.4,40"/>
    <polygon points="102,40 110,40 108.8,31 103.2,31"/>
    <polygon points="103,31 109,31 106,20"/>
  </g>
  <line x1="22" y1="20" x2="22" y2="14" stroke="#E5B748" stroke-width="1.8" stroke-linecap="round"/>
  <line x1="106" y1="20" x2="106" y2="14" stroke="#E5B748" stroke-width="1.8" stroke-linecap="round"/>
</svg>""",

    # ------------------------------------------------------------------
    # U7: XMUShimaoTwinTowers — Twin Parallel 300m Sail Towers + Central Emall
    # ------------------------------------------------------------------
    "XMUShimaoTwinTowers": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="sailGlass" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8FD0F2"/>
      <stop offset="50%" stop-color="#4A93C2"/>
      <stop offset="100%" stop-color="#285E85"/>
    </linearGradient>
    <linearGradient id="emallWall" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F6F3EC"/>
      <stop offset="100%" stop-color="#D8D3C7"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="109" rx="56" ry="11.5" fill="#0B161B" opacity="0.28"/>
  <ellipse cx="64" cy="106.5" rx="55" ry="10.8" fill="#E2DFD7" stroke="#9B968A" stroke-width="1.2"/>

  <!-- Left 300m Parallel Sail Tower (Conrad: vertical left edge, billowing curved right sail) -->
  <path d="M22 104 L22 18 Q24 12 29 14 Q45 25 46 60 L46 104 Z" fill="url(#sailGlass)" stroke="#1D4766" stroke-width="1.3"/>
  <!-- Left Crown Open Steel Lattice -->
  <path d="M22 25 L41 25 M23 19 L36 19 M26 14 L26 26 M32 16 L32 26" stroke="#E9F2F8" stroke-width="1.1"/>
  <!-- Left Horizontal Silver Ribs -->
  <g stroke="#CDE6F5" stroke-width="0.9" opacity="0.72">
    <line x1="22.5" y1="35" x2="42.5" y2="35"/>
    <line x1="22.5" y1="45" x2="44.8" y2="45"/>
    <line x1="22.5" y1="55" x2="45.6" y2="55"/>
    <line x1="22.5" y1="65" x2="45.6" y2="65"/>
    <line x1="22.5" y1="75" x2="45.6" y2="75"/>
    <line x1="22.5" y1="85" x2="45.6" y2="85"/>
    <line x1="22.5" y1="95" x2="45.6" y2="95"/>
  </g>
  <line x1="22" y1="18" x2="22" y2="104" stroke="#EBF4FA" stroke-width="1.8"/>

  <!-- Right 300m Parallel Sail Tower (Shimao: SAME parallel orientation |) + |)!) -->
  <path d="M82 104 L82 15 Q84 9 89 11 Q105 22 106 58 L106 104 Z" fill="url(#sailGlass)" stroke="#1D4766" stroke-width="1.3"/>
  <!-- Right Crown Open Steel Lattice -->
  <path d="M82 22 L101 22 M83 16 L96 16 M86 11 L86 23 M92 13 L92 23" stroke="#E9F2F8" stroke-width="1.1"/>
  <!-- Right Horizontal Silver Ribs -->
  <g stroke="#CDE6F5" stroke-width="0.9" opacity="0.72">
    <line x1="82.5" y1="32" x2="102.5" y2="32"/>
    <line x1="82.5" y1="42" x2="104.8" y2="42"/>
    <line x1="82.5" y1="52" x2="105.6" y2="52"/>
    <line x1="82.5" y1="62" x2="105.6" y2="62"/>
    <line x1="82.5" y1="72" x2="105.6" y2="72"/>
    <line x1="82.5" y1="82" x2="105.6" y2="82"/>
    <line x1="82.5" y1="92" x2="105.6" y2="92"/>
  </g>
  <line x1="82" y1="15" x2="82" y2="104" stroke="#EBF4FA" stroke-width="1.8"/>

  <!-- Central Freestanding Shimao Emall Podium strictly BETWEEN the twin towers (with clean air gap!) -->
  <rect x="49.5" y="84" width="29" height="20" rx="1.5" fill="url(#emallWall)" stroke="#8F8A7E" stroke-width="1.1"/>
  <!-- Upper Blue Ribbon Window -->
  <rect x="51" y="86.5" width="26" height="3.2" fill="#3B86B8"/>
  <!-- Big LED Screen + Emall Gold Accent + Colorful Banners -->
  <rect x="66.5" y="91.5" width="9.5" height="6.2" rx="0.6" fill="#364C60"/>
  <rect x="59.5" y="93.2" width="5.5" height="2.6" rx="0.4" fill="#D59A34"/>
  <rect x="52" y="91.5" width="2.4" height="6.2" fill="#D45A45"/>
  <rect x="55.2" y="91.5" width="2.4" height="6.2" fill="#388D96"/>
  <!-- Ground Shopping Canopy -->
  <rect x="50.5" y="99.5" width="27" height="4.5" fill="#2E688E"/>
</svg>""",
}


def main():
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    CS2_TEX_DIR.mkdir(parents=True, exist_ok=True)

    # Collect existing TextureAssets CIDs to prevent any collision
    existing_cids: set[str] = set()
    for p in CS2_TEX_DIR.glob("*.cid"):
        existing_cids.add(p.read_text(encoding="utf-8").strip())

    manifest: dict[str, dict] = {}
    thumbs: list[tuple[str, Image.Image]] = []

    for name, svg_src in SVGS.items():
        svg_path = ICONS_DIR / f"{name}_Icon.svg"
        svg_path.write_text(svg_src.strip() + "\n", encoding="utf-8")

        png128 = ICONS_DIR / f"{name}_Icon_128.png"
        png256 = ICONS_DIR / f"{name}_Icon_256.png"
        for sz, out_p in ((128, png128), (256, png256)):
            subprocess.run(
                [str(INKSCAPE), str(svg_path), f"--export-filename={out_p}", f"--export-width={sz}", f"--export-height={sz}"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        im = Image.open(png128).convert("RGBA")
        assert im.size == (128, 128)
        im.save(png128, format="PNG")
        thumbs.append((name, im))

        # Remove any older TextureAssets copy for this upgrade icon to avoid duplicates
        for old in CS2_TEX_DIR.glob(f"{name}_Icon_128_*"):
            old.unlink()

        # Deterministic 32-hex CID + CS2 TextureAssets filename `<Name>_Icon_128_<hash>.png`
        cid = hashlib.md5(f"XMU_v1.0.0_ICON_{name}_128".encode("utf-8")).hexdigest()
        # Ensure we use the file content hash suffix like CS2's own importer (`<stem>_<md5>.png`)
        content_hash = hashlib.md5(png128.read_bytes()).hexdigest()
        dest_png = CS2_TEX_DIR / f"{name}_Icon_128_{content_hash}.png"
        dest_cid = CS2_TEX_DIR / f"{name}_Icon_128_{content_hash}.png.cid"
        shutil.copy2(png128, dest_png)
        dest_cid.write_text(cid, encoding="utf-8")

        manifest[name] = {
            "cid": cid,
            "uri": f"assetdb://global/{cid}",
            "file": dest_png.name,
        }
        print(f"  [ICON] {name:22s} -> {dest_png.name} (CID={cid})")

    # Save icon CID manifest for apply_v1_all_upgrades_prefabs.py!
    (ICONS_DIR / "v1_upgrade_icons_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Render clean dark-UI contact sheet (matching CS2's dark upgrade bar backdrop!) for visual QA!
    sheet_w = 7 * 150 + 20
    sheet_h = 200
    sheet = Image.new("RGBA", (sheet_w, sheet_h), (28, 34, 42, 255))
    dr = ImageDraw.Draw(sheet)
    for idx, (name, im) in enumerate(thumbs):
        x = 20 + idx * 150
        # CS2-style dark rounded upgrade button box
        dr.rounded_rectangle([x - 6, 14, x + 134, 154], radius=12, fill=(46, 56, 68, 255), outline=(86, 102, 118, 255), width=2)
        sheet.alpha_composite(im, (x, 20))
        dr.text((x + 4, 166), name.replace("XMU", ""), fill=(228, 236, 244, 255))
    sheet_path = ICONS_DIR / "v1_upgrade_icons_contact_sheet.png"
    sheet.save(sheet_path, format="PNG")
    print(f"[QA] Saved 7-icon contact sheet to {sheet_path}")


if __name__ == "__main__":
    main()
