"""Authenticated pixel views. Crops retain parent bytes and exact crop lineage."""
from dataclasses import dataclass
from io import BytesIO
import json
from PIL import Image, ImageDraw, ImageFont
from . import local_visual_grounding as old
from .document_extraction import config_hash, sha256
from .tactical_geometry import require

VERSION = "authenticated-tactical-pixel-views-v1"
_TOKEN = object()
# Original 2160x1200 renderer: label y=.872; axes x=.045+i*.325,
# y=.40..79, width .285. Keep label and pitch, omit metric captions.
REAL_BOXES = {"T0":(80,135,735,735), "T1":(782,135,1437,735), "T2":(1484,135,2139,735)}
SYNTHETIC_BOXES = {"T0":(0,0,400,600), "T1":(400,0,800,600), "T2":(800,0,1200,600)}


@dataclass(frozen=True, init=False, repr=False)
class PixelView:
    parent: old.TrustedVisualInput
    _png: bytes
    _metadata: bytes
    binding_id: str

    def __init__(self,parent,png,metadata,*,_token=None):
        require(_token is _TOKEN,"PIXEL_FACTORY_REQUIRED")
        object.__setattr__(self,"parent",parent);object.__setattr__(self,"_png",png)
        raw=old.contracts.canonical(metadata)
        object.__setattr__(self,"_metadata",raw);object.__setattr__(self,"binding_id",sha256(raw))

    def metadata(self):
        return json.loads(self._metadata)


def _pixels(parent,panel,scale):
    meta=old.verify_input(parent)
    require(meta["rights"] in ("PROJECT_OWNED","CONDITIONAL_LOCAL_NONCOMMERCIAL_RESEARCH"),"PIXEL_RIGHTS_ESCALATION_FORBIDDEN")
    if meta["kind"]=="AUTHENTICATED_FOOTBALL_STORYBOARD":
        require(meta["rights"]=="CONDITIONAL_LOCAL_NONCOMMERCIAL_RESEARCH"
                and meta.get("rights_document_sha256")==old.SOURCE_LICENSE
                and meta.get("attribution")=="StatsBomb Open Data | statsbomb.com","SOURCE_PIXEL_RIGHTS_CHANGED")
    require(panel in (*old.PANELS,"FULL") and type(scale) is int and scale in (1,2),"INVALID_PIXEL_VIEW_CONFIG")
    if panel=="FULL":
        require(scale==1,"FULL_IMAGE_RESCALE_FORBIDDEN")
        return parent._png,None
    if meta["kind"]=="AUTHENTICATED_FOOTBALL_STORYBOARD":
        require(meta["dimensions"]==[2160,1200] and meta["renderer_version"]==old.storyboard.VERSION,"RENDERER_LAYOUT_CHANGED")
        bbox=REAL_BOXES[panel]
    else:
        require(meta.get("fixture_series")=="TACTICAL_SYNTHETIC_V1" and meta["dimensions"]==[1200,600],"UNSUPPORTED_CROP_PARENT")
        bbox=SYNTHETIC_BOXES[panel]
    with Image.open(BytesIO(parent._png)) as image:
        image.verify()
    with Image.open(BytesIO(parent._png)) as image:
        crop=image.crop(bbox)
        if scale==2:crop=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST)
        out=BytesIO();crop.save(out,format="PNG");return out.getvalue(),list(bbox)


def pixel_view(parent,panel="FULL",scale=1):
    meta=old.verify_input(parent);png,bbox=_pixels(parent,panel,scale)
    labels=meta["allowed_panels"] if panel=="FULL" else [meta["allowed_panels"][old.PANELS.index(panel)]]
    value={"version":VERSION,"parent_binding_id":parent.binding_id,"parent_image_sha256":meta["image_sha256"],
           "image_sha256":sha256(png),"panel_selection":panel,"allowed_panels":labels,"crop_xyxy":bbox,"scale":scale,
           "renderer_provenance_sha256":meta.get("renderer_provenance_sha256"),
           "source_panels":meta.get("source_panels",[]),"scientific_status":"REVIEW_REQUIRED",
           "human_review":"PENDING","external_ai_transmission":"NOT_AUTHORIZED"}
    return PixelView(parent,png,value,_token=_TOKEN)


def verify_view(view):
    require(type(view) is PixelView,"AUTHENTICATED_PIXEL_VIEW_REQUIRED")
    require(sha256(view._metadata)==view.binding_id,"PIXEL_METADATA_CHANGED")
    m=view.metadata();expected=pixel_view(view.parent,m["panel_selection"],m["scale"])
    require(expected._png==view._png and expected._metadata==view._metadata,"PIXEL_LINEAGE_CHANGED")
    return m


def synthetic_storyboard(identifier):
    """Independent scene definitions; expected labels are authored in a fixture.

    Project-owned invented positions, never a StatsBomb frame or ground-truth
    prediction produced by the model. Coordinates here are drawing pixels only.
    """
    scenes={
        "DEV01":[("T0",[(100,250),(150,350)],True), ("T1",[(280,270)],True), ("T2",[],False)],
        "DEV02":[("T0",[(80,250),(300,370)],False),("T1",[(120,270),(280,270),(310,400)],True),("T?",[(250,340)],True)],
        "HOLD01":[("T0",[(80,260),(120,360),(160,420)],True),("T1",[],True),("T2",[(250,260),(280,360)],False)],
        "HOLD02":[("T?",[],False),("T1",[(130,250),(250,250)],True),("T2",[(300,380)],True)]}
    require(identifier in scenes,"UNKNOWN_TACTICAL_SYNTHETIC")
    im=Image.new("RGB",(1200,600),"white");draw=ImageDraw.Draw(im)
    # Fixed installed font; fingerprint included in preregistration by runner.
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",30)
    small=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",16)
    for i,(label,markers,camera) in enumerate(scenes[identifier]):
        x=i*400
        if identifier=="HOLD02" and i==0:
            draw.text((x+80,60),"CONTROL",fill="black",font=font)
            draw.line((x+60,240,x+330,370),fill="purple",width=5)
            continue
        draw.text((x+160,40),label,fill="black",font=font)
        draw.rectangle((x+25,130,x+375,480),fill="#eef8eb",outline="black",width=3)
        draw.line((x+200,130,x+200,480),fill="gray",width=2)
        draw.ellipse((x+160,265,x+240,345),outline="gray",width=2)
        draw.rectangle((x+25,250,x+65,360),outline="gray",width=2)
        draw.rectangle((x+335,250,x+375,360),outline="gray",width=2)
        if camera:
            draw.polygon([(x+45,155),(x+350,170),(x+345,455),(x+55,455)],outline="green",width=4)
            draw.text((x+65,180),"CAMERA REGION",fill="green",font=small)
        draw.ellipse((x+190,295,x+210,315),fill="#0072b2",outline="black",width=2)
        for px,py in markers:draw.ellipse((x+px-10,py-10,x+px+10,py+10),fill="#d55e00",outline="black",width=2)
        draw.text((x+35,500),"BLUE actor / ORANGE defenders",fill="black",font=small)
    draw.text((20,565),"PROJECT-OWNED SYNTHETIC - NOT STATSBOMB",fill="black",font=small)
    out=BytesIO();im.save(out,format="PNG");png=out.getvalue()
    labels=[x[0] if x[0] in old.PANELS else "UNKNOWN" for x in scenes[identifier]]
    meta={"version":VERSION,"kind":"PROJECT_OWNED_SYNTHETIC","fixture_series":"TACTICAL_SYNTHETIC_V1",
          "fixture_id":identifier,"image_sha256":sha256(png),"dimensions":[1200,600],"allowed_panels":labels,
          "rights":"PROJECT_OWNED","scientific_status":"REVIEW_REQUIRED","human_review":"PENDING",
          "benchmark_status":"NOT_ASSESSED","external_ai_transmission":"NOT_AUTHORIZED"}
    return old.TrustedVisualInput(png,meta,_token=old._TOKEN)
