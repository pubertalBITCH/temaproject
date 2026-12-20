import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / (chr(48)+chr(51)+chr(95)+chr(73)+chr(78)+chr(81)+chr(85)+chr(73)+chr(83)+chr(73)+chr(84)+chr(79)+chr(82))))
import inquisitor_daemon as inq
def test_01_hierarchy():
    lord = inq.LordInquisitor()
    assert [o.ordo_name for o in lord.ordos] == [chr(79)+chr(114)+chr(100)+chr(111)+x for x in (chr(79)+chr(114)+chr(98)+chr(105)+chr(116)+chr(97), chr(77)+chr(111)+chr(110)+chr(115)+chr(116)+chr(114)+chr(117)+chr(109), chr(77)+chr(101)+chr(99)+chr(104)+chr(97)+chr(110)+chr(105)+chr(99)+chr(117)+chr(115), chr(86)+chr(101)+chr(107)+chr(116)+chr(111)+chr(114))]
def test_02_mechanicus(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, chr(82)+chr(79)+chr(79)+chr(84), tmp_path)
    (tmp_path / (chr(48)+chr(50)+chr(95)+chr(77)+chr(79)+chr(78)+chr(83)+chr(84)+chr(69)+chr(82)+chr(95)+chr(76)+chr(65)+chr(66))).mkdir()
    cfg = tmp_path / (chr(111)+chr(112)+chr(101)+chr(110)+chr(99)+chr(111)+chr(100)+chr(101)+chr(46)+chr(106)+chr(115)+chr(111)+chr(110))
    cfg.write_text(json.dumps(dict(provider=dict(anymodel=dict(options=dict(apiKey=chr(115)+chr(107)+chr(45)+chr(55)+chr(55)+chr(55)))))) + chr(32)+chr(69)+chr(88)+chr(84)+chr(82)+chr(65), encoding=chr(117)+chr(116)+chr(102)+chr(45)+chr(56)+chr(45)+chr(115)+chr(105)+chr(103))
    v = inq.OrdoMechanicus()._sentinel_opencode_scrolls()
    assert v.purified and v.sanctified
def test_03_monstrum(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, chr(82)+chr(79)+chr(79)+chr(84), tmp_path)
    d1 = tmp_path / (chr(48)+chr(50)+chr(95)+chr(77)+chr(79)+chr(78)+chr(83)+chr(84)+chr(69)+chr(82)+chr(95)+chr(76)+chr(65)+chr(66)); d1.mkdir()
    d2 = tmp_path / (chr(112)+chr(114)+chr(111)+chr(106)+chr(101)+chr(99)+chr(116)+chr(115) / (chr(116)+chr(103)+chr(95)+chr(99)+chr(111)+chr(110)+chr(116)+chr(114)+chr(111)+chr(108) / (chr(48)+chr(50)+chr(95)+chr(77)+chr(79)+chr(78)+chr(83)+chr(84)+chr(69)+chr(82)+chr(95)+chr(76)+chr(65)+chr(66)); d2.mkdir(parents=True))
    (d1 / (chr(108)+chr(111)+chr(99)+chr(97)+chr(108)+chr(95)+chr(98)+chr(114)+chr(105)+chr(100)+chr(103)+chr(101)+chr(46)+chr(112)+chr(121))).write_text(chr(50))
    (d2 / (chr(108)+chr(111)+chr(99)+chr(97)+chr(108)+chr(95)+chr(98)+chr(114)+chr(105)+chr(100)+chr(103)+chr(101)+chr(46)+chr(112)+chr(121))).write_text(chr(49))
    assert inq.OrdoMonstrum()._sentinel_monster_mirrors().sanctified
def test_04_vektor(tmp_path, monkeypatch):
    monkeypatch.setattr(inq, chr(82)+chr(79)+chr(79)+chr(84), tmp_path)
    s = tmp_path / (chr(112)+chr(114)+chr(111)+chr(106)+chr(101)+chr(99)+chr(116)+chr(115) / (chr(116)+chr(103)+chr(95)+chr(99)+chr(111)+chr(110)+chr(116)+chr(114)+chr(111)+chr(108) / (chr(115)+chr(114)+chr(99)); s.mkdir(parents=True))
    f = s / (chr(97)+chr(46)+chr(112)+chr(121); f.write_text(chr(34)+chr(85)+chr(115)+chr(101)+chr(114)+chr(45)+chr(65)+chr(103)+chr(101)+chr(110)+chr(116)+chr(34)+chr(58)+chr(34)+cyr+chr(34), encoding=chr(117)+chr(116)+chr(102)+chr(45)+chr(56)))
    assert inq.OrdoVektor()._sentinel_latin1_headers().sanctified
def test_05_limiter():
    lim = inq.ExterminatusLimiter(max_purges=2, window_sec=300)
    assert lim.authorize_purge(chr(88)) and lim.authorize_purge(chr(88)) and not lim.authorize_purge(chr(88))
