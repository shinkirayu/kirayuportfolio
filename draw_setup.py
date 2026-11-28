"""Draw the desk electronics at the room's display resolution, then export 2x layers."""
import json
from math import cos, sin, tau
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent
INK = "#1b1721"


def layer():
    image = Image.new("RGBA", (836, 470))
    return image, ImageDraw.Draw(image)


def polygon(draw, points, fill, outline=None):
    draw.polygon(points, fill=fill, outline=outline)


def interpolate(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def surface(draw, corners):
    """Draw details on a face in its own coordinates, so they follow the face."""
    tl, tr, br, bl = corners

    def point(u, v):
        return tuple(round(i) for i in interpolate(interpolate(tl, tr, u), interpolate(bl, br, u), v))

    def patch(points, fill, outline=None):
        polygon(draw, [point(u, v) for u, v in points], fill, outline)

    def box(u, v, w, h, fill):
        patch([(u, v), (u+w, v), (u+w, v+h), (u, v+h)], fill)

    def line(points, fill):
        draw.line([point(u,v) for u,v in points], fill=fill)

    return patch, box, line


def project(x, height, depth):
    """Project from the desk's world coordinates onto the room's pixel grid."""
    return round((913+x*depth)/2), round((410+(113-height)*depth)/2)


def tower():
    image, d = layer()
    # Same vanishing point, tabletop height and depth scale as make_desk.P.
    # Leave a small clearance at the junction of the left and back walls.
    west, east, back, front = -614, -560, 1.012, 1.089
    def corners(h):
        return [project(x,h,z) for x,z in [(west,front),(east,front),(east,back),(west,back)]]
    top, foot = corners(103), corners(0)
    left = [top[0],top[1],foot[1],foot[0]]
    glass = [top[1],top[2],foot[2],foot[1]]
    polygon(d, top, "#514652", INK)
    polygon(d, left, "#352a3d", INK)
    polygon(d, glass, "#30273b", INK)
    for face, is_glass in [(left, False), (glass, True)]:
        patch, box, line = surface(d, face)
        # Black case, tinted glass, and the reference's bright violet fan rings.
        box(.07,.065,.86,.87,"#191524")
        box(.11,.10,.78,.76,"#291a37")
        if is_glass:
            patch([(.11,.10),(.89,.10),(.89,.18),(.15,.57),(.11,.57)], "#40314d")
            box(.18,.50,.68,.09,"#4c365e")
            line([(.21,.54),(.77,.54)], "#a14fc8")
            for u in (.63,.71,.79):
                box(u,.28,.045,.19,"#8f44b2")
            line([(.28,.28),(.47,.31),(.58,.42),(.57,.55)], "#8651a8")
            line([(.30,.31),(.44,.35),(.52,.45),(.51,.54)], "#5c367d")
        else:
            box(.14,.47,.20,.36,"#463151")
            for v in (.54,.61,.68,.75):
                line([(.41,v),(.83,v)], "#62436d")
        fans = [(.36,.30,.23,.12),(.32,.73,.17,.078),(.71,.72,.17,.077)] if is_glass else [(.49,.28,.30,.146)]
        octagon = [(-.48,-1),(.48,-1),(1,-.52),(1,.52),(.48,1),(-.48,1),(-1,.52),(-1,-.52)]
        for cx,cy,rx,ry in fans:
            for size,col in [(1.12,"#53305f"),(1,"#a83ec9"),(.78,"#d65aef"),(.47,"#391e51")]:
                patch([(cx+x*rx*size,cy+y*ry*size) for x,y in octagon],col)
            line([(cx-rx*.30,cy-ry*.76),(cx+rx*.29,cy-ry*.76)], "#ecabf8")
            box(cx-.04,cy-.026,.08,.052,"#6a3883")
        line([(.07,.10),(.07,.90)],"#61546b")
        line([(.12,.92),(.89,.92)],"#4a3a53")
    d.line([top[1],foot[1]],fill="#5d5064")
    return image


def monitor():
    image, d = layer()
    # The screen spans the long leg of the desk, with its left side nearer the camera.
    def edge(height, inset=0):
        return [project(x, height+tilt, z) for x,z,tilt in
                [(-579,1.387-inset,-2),(-583,1.288,0),(-583,1.214,2),(-579,1.122+inset,4)]]

    polygon(d, [project(x,0,z) for x,z in
                [(-592,1.267),(-563,1.267),(-558,1.231),(-578,1.216),(-598,1.226)]], "#322833", INK)
    polygon(d, [project(x,h,z) for x,h,z in
                [(-578,0,1.244),(-569,0,1.244),(-569,37,1.244),(-578,37,1.244)]], "#443746", INK)

    top, bottom = edge(103), edge(31)
    polygon(d, top + bottom[::-1], "#292332", INK)
    d.line(top, fill="#695967")
    d.line([top[0],bottom[0]], fill="#4d4353")
    inner, lower = edge(98,.009), edge(35,.009)
    for i in range(3):
        polygon(d, [inner[i],inner[i+1],lower[i+1],lower[i]], ["#3d3264","#44336b","#30274e"][i])

    def at(u,v):
        pos = min(u*3,2.9999)
        i=int(pos)
        return tuple(round(p) for p in interpolate(interpolate(inner[i],inner[i+1],pos-i),
                                                   interpolate(lower[i],lower[i+1],pos-i),v))

    def bar(a,b,v,color):
        d.line([at(a,v),at(b,v)],fill=color)

    def block(a,b,c,e,col):
        polygon(d,[at(a,c),at(b,c),at(b,e),at(a,e)],col)

    block(.025,.98,.035,.095,"#6c5b81")
    block(.15,.49,.19,.37,"#554081")
    block(.15,.49,.40,.56,"#51397c")
    block(.15,.49,.59,.75,"#4b3673")
    block(.49,.55,.13,.92,"#2a2344")
    for row in range(15):
        v=.16+row*.048
        bar(.505,.534,v,"#8e79a1" if row%4==0 else "#635578")
    block(.025,.14,.17,.90,"#272335")
    block(.56,.96,.18,.89,"#29253b")
    block(.61,.91,.32,.67,"#413655")
    block(.61,.91,.32,.39,"#7b648c")
    block(.68,.85,.56,.61,"#735681")
    for i,col in enumerate(["#ce8c79","#d5bc83","#83a6b4","#b398cb","#aa80bc","#e1a487","#7d8fbd","#c2af85"]):
        bar(.052,.083,.18+i*.087,col)
    for i,(a,b) in enumerate([(.20,.39),(.24,.47),(.25,.36),(.25,.45),(.20,.42),(.23,.47),(.24,.34),(.20,.39)]):
        v=.23+i*.081
        bar(a,a+.07,v,["#be98ba","#c0a3ad","#a0a5c5"][i%3])
        bar(a+.09,b,v,"#8d7cac")
    bar(.64,.75,.46,"#a38baa")
    bar(.64,.80,.51,"#7a6b93")
    bar(.16,.96,.93,"#544663")
    d.point(bottom[-1], fill="#ae849e")
    return image


def peripheral(points, at):
    """Lift the painted peripheral from the desk reference, without its mousepad."""
    with Image.open(ROOT / "parts/desk_items.png") as source:
        crop = source.convert("RGBA")
    mask = Image.new("L", crop.size)
    ImageDraw.Draw(mask).polygon(points,fill=255)
    crop.putalpha(ImageChops.multiply(mask,crop.getchannel("A")))
    crop = crop.crop(crop.getbbox())
    image = Image.new("RGBA", (1672, 940))
    image.alpha_composite(crop, at)
    return image


def keyboard():
    """Draw a compact keyboard directly on the room's pixel grid."""
    image, d = layer()
    # Long edges run along the long leg of the desk; the short edges are
    # parallel to its crosswise edge. The bottom is on the tabletop (h=0).
    back, front, near, far = -553, -515, 1.36, 1.195
    corners = [(back,near),(back,far),(front,far),(front,near)]
    # The back feet raise the key deck slightly while the case stays aligned.
    face = [project(x,8 if x == back else 4,z) for x,z in corners]
    base = [project(x,0,z) for x,z in corners]
    polygon(d,[face[0],face[3],base[3],base[0]],"#2d242e",INK)
    polygon(d,[face[3],face[2],base[2],base[3]],"#332936",INK)
    polygon(d,face,"#292531",INK)
    _, box, line = surface(d,face)
    line([(.03,.035),(.96,.035)],"#615161")
    line([(.02,.91),(.96,.91)],"#665365")

    # Leave dark gutters around each row, and use longer modifier keys.
    rows = [
        (1.5, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.5),
        (1.65, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.35),
        (2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2),
        (1.25, 1.25, 1.2, 5.1, 1.2, 1, 1, 1),
    ]
    caps = ("#83788c","#8a7e91","#84788c","#8b7e90")
    for row, keys in enumerate(rows):
        u, v = .055, .16+row*.195
        for column, width in enumerate(keys):
            step = .89*width/sum(keys)
            color = "#b7a5b2" if row == 3 and column == 3 else caps[(column+row)%len(caps)]
            box(u,v,step-.025,.065,color)
            u += step
    line([(.93,.94),(.96,.94)],"#a4718d")
    return image


def mouse():
    return peripheral([(257,114),(262,109),(269,107),(274,107),(280,110),
                       (283,114),(283,118),(278,121),(268,121),(260,119)], (289,526))


def mug():
    """A ceramic mug whose rim and foot share the desk's projection."""
    image, d = layer()
    def ring(height, radius, depth_radius):
        return [project(-541 + radius*cos(a), height, 1.354 + depth_radius*sin(a))
                for a in (tau*i/24 for i in range(24))]

    foot, rim = ring(1, 10, .023), ring(27, 10, .040)
    left = min(x for x, _ in rim)
    y = min(y for _, y in rim)
    handle = [(left+1,y+5),(left-3,y+5),(left-6,y+8),
              (left-6,y+12),(left-4,y+15),(left+1,y+15)]
    d.line(handle, fill="#443039", width=3)
    d.line(handle, fill="#b98465", width=1)
    # Join the widest points of both circles to fill the visible ceramic wall.
    tl,tr = min(rim),max(rim)
    bl,br = min(foot),max(foot)
    polygon(d,[tl,tr,br,bl], "#e0b795", INK)
    polygon(d,foot,"#c99877",INK)
    d.line([(tl[0]+2,tl[1]+3),(bl[0]+2,bl[1]-1)],fill="#b8886e")
    d.line([(tr[0]-2,tr[1]+3),(br[0]-2,br[1]-1)],fill="#f5d4b1")
    polygon(d,rim,"#f6d7b6",INK)
    polygon(d,ring(27,7,.027),"#8e6052")
    return image


def main():
    path = ROOT / "layout.json"
    layout = json.loads(path.read_text(encoding="utf-8"))
    for name, art in [("pc", tower()), ("monitor_display", monitor()), ("keyboard", keyboard()),
                      ("mouse", mouse()), ("mug", mug())]:
        piece = next((p for p in layout["pieces"] if p["name"] == name), None)
        if piece is None:
            continue
        x0,y0,x1,y1 = art.getbbox()
        file_name = f"{name}.png"
        scale = 2 if art.width == 836 else 1
        sprite = art.crop((x0,y0,x1,y1))
        if scale == 2:
            sprite = sprite.resize((sprite.width*2,sprite.height*2),Image.Resampling.NEAREST)
        sprite.save(ROOT/"parts"/file_name)
        piece.update(x=x0*scale, y=y0*scale)
    path.write_text(json.dumps(layout,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
