"""
face.py — Nova Therapy Face (Enhanced Emotions + Mic Indicator)
"""

import pygame
import threading
import math
import time
import random

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

IDLE       = "idle"
LISTENING  = "listening"
THINKING   = "thinking"
SPEAKING   = "speaking"
HAPPY      = "happy"
SAD        = "sad"
EXCITED    = "excited"
CONFUSED   = "confused"
EMPATHETIC = "empathetic"
CALM       = "calm"
LOVE       = "love"
SHY        = "shy"
SURPRISED  = "surprised"
ANGRY      = "angry"

BG          = (12,  15,  22)
FACE_COL    = (190, 240, 250)
WHITE       = (255, 255, 255)
CHEEK_COL   = (255, 150, 175)
DARK        = (10,  20,  35)
GRAY        = (100, 115, 130)
TEAR_COL    = (110, 175, 255)
HEART_COL   = (255,  60, 130)
SPARKLE_COL = (255, 235,  80)
MIC_ON      = (50,  255, 160)
MIC_OFF     = (60,   70,  90)

IRIS_COL = {
    IDLE:       (0,   200, 240),
    LISTENING:  (0,   230, 200),
    THINKING:   (160,  90, 255),
    SPEAKING:   (0,   255, 200),
    HAPPY:      (50,  255, 120),
    SAD:        (80,  120, 255),
    EXCITED:    (255, 210,  30),
    CONFUSED:   (255, 150,  40),
    EMPATHETIC: (80,  215, 155),
    CALM:       (120, 230, 190),
    LOVE:       (255, 130, 180),
    SHY:        (215, 155, 235),
    SURPRISED:  (255, 235,  80),
    ANGRY:      (255,  60,  60),
}

STATUS_LABEL = {
    IDLE:       "STANDBY",
    LISTENING:  "LISTENING...",
    THINKING:   "THINKING...",
    SPEAKING:   "SPEAKING",
    HAPPY:      "HAPPY",
    SAD:        "SAD",
    EXCITED:    "EXCITED!",
    CONFUSED:   "CONFUSED?",
    EMPATHETIC: "EMPATHETIC",
    CALM:       "CALM",
    LOVE:       "LOVE",
    SHY:        "SHY",
    SURPRISED:  "SURPRISED!",
    ANGRY:      "ALERT",
}

FACE_OUTLINE = {
    ANGRY:      (255,  60,  60),
    LOVE:       (255, 130, 180),
    EXCITED:    (255, 210,  30),
    HAPPY:      (50,  255, 120),
    SAD:        (80,  120, 255),
    EMPATHETIC: (80,  215, 155),
    CALM:       (120, 230, 190),
    SURPRISED:  (255, 235,  80),
    SHY:        (215, 155, 235),
}

def _lerp(a, b, t):
    return a + (b - a) * t

class NovaFace:
    def __init__(self, fullscreen=True):
        pygame.init()
        if fullscreen:
            info = pygame.display.Info()
            self.W, self.H = info.current_w, info.current_h
            self.screen = pygame.display.set_mode(
                (self.W, self.H),
                pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF)
        else:
            self.W, self.H = 800, 600
            self.screen = pygame.display.set_mode((self.W, self.H))

        pygame.display.set_caption("Nova Therapy")
        pygame.mouse.set_visible(False)
        self.clock   = pygame.time.Clock()
        self.state   = IDLE
        self.running = True
        self._base_cx = self.W // 2
        self._base_cy = self.H // 2
        self.cx = float(self._base_cx)
        self.cy = float(self._base_cy)
        self.look_x = 0.0
        self.look_y = 0.0
        self._tlx   = 0.0
        self._tly   = 0.0
        self._t          = 0.0
        self._blink_dur  = 0.0
        self._blink_t    = 0.0
        self._next_blink = random.uniform(2.5, 5.0)
        self._mouth_open = 0.0
        self._dot_phase  = 0
        self._iris_r = 0.0
        self._iris_g = 200.0
        self._iris_b = 240.0
        self._font_sm  = pygame.font.SysFont("monospace", 16, bold=True)
        self._font_md  = pygame.font.SysFont("monospace", 20, bold=True)
        self._font_big = pygame.font.SysFont("monospace", 28, bold=True)
        # ── Pre-allocated surfaces (مش بيتعملوا كل frame) ──
        self._overlay   = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        self._cheek_s   = pygame.Surface((72, 36),         pygame.SRCALPHA)
        self._bar_surfs = [pygame.Surface((6, 40), pygame.SRCALPHA)
                           for _ in range(5)]

        self.cam = None
        if CV2_AVAILABLE:
            threading.Thread(target=self._camera_loop, daemon=True).start()

    def set_state(self, state):
        self.state = state

    def _camera_loop(self):
        self.cam = cv2.VideoCapture(0)
        cascade  = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        while self.running:
            ok, frame = self.cam.read()
            if not ok:
                time.sleep(0.1); continue
            small = cv2.resize(frame, (320, 240))
            gray  = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.3, 5)
            h, w  = small.shape[:2]
            if len(faces) > 0:
                x, y, fw, fh = faces[0]
                self._tlx = -((x + fw//2 - w//2) / w) * 18
                self._tly =  ((y + fh//2 - h//2) / h) * 12
            else:
                self._tlx *= 0.9; self._tly *= 0.9
            time.sleep(0.1)

    def _update(self, dt):
        self._t += dt
        t = self._t
        s = self.state
        self.look_x = _lerp(self.look_x, self._tlx, 0.08)
        self.look_y = _lerp(self.look_y, self._tly, 0.08)
        tr, tg, tb = IRIS_COL.get(s, (0, 200, 240))
        sp = 3.0 * dt
        self._iris_r = _lerp(self._iris_r, tr, sp)
        self._iris_g = _lerp(self._iris_g, tg, sp)
        self._iris_b = _lerp(self._iris_b, tb, sp)
        bcx, bcy = self._base_cx, self._base_cy
        if s == HAPPY:
            self.cy = bcy + math.sin(t * 3.5) * 6
        elif s == EXCITED:
            self.cy = bcy + math.sin(t * 7) * 10
            self.cx = bcx + math.sin(t * 5) * 4
        elif s == SAD:
            self.cy = _lerp(self.cy, bcy + 15, 0.05); self.cx = bcx
        elif s == ANGRY:
            self.cx = bcx + math.sin(t * 22) * 7; self.cy = bcy
        elif s == SHY:
            self.cy = _lerp(self.cy, bcy + 10, 0.05); self.cx = bcx
        elif s == SURPRISED:
            self.cy = bcy + math.sin(t * 8) * 5
        elif s == CALM:
            self.cy = bcy + math.sin(t * 1.2) * 5
        elif s == LOVE:
            self.cy = bcy + math.sin(t * 2) * 7
        elif s == EMPATHETIC:
            self.cy = bcy + math.sin(t * 1.5) * 4
        elif s == CONFUSED:
            self.cx = bcx + math.sin(t * 2.5) * 5
        elif s == THINKING:
            self.cx = bcx + math.sin(t * 1.8) * 4
        else:
            self.cx = _lerp(self.cx, bcx, 0.08)
            self.cy = _lerp(self.cy, bcy, 0.08)
        self._blink_t += dt
        if self._blink_t >= self._next_blink and self._blink_dur == 0:
            self._blink_dur  = 0.13
            self._next_blink = random.uniform(2.5, 6.0)
            self._blink_t    = 0.0
        if self._blink_dur > 0:
            self._blink_dur = max(0.0, self._blink_dur - dt)
        self._mouth_open = _lerp(self._mouth_open,
            1.0 if s == SPEAKING else 0.0, 0.2)
        if s == THINKING:
            self._dot_phase = int(t * 2.5) % 3

    def _draw_eye(self, ex, ey, iris_col):
        r_outer = 42; r_iris = 27; r_pupil = 14
        lx = int(self.look_x); ly = int(self.look_y)
        blink = 1.0
        if self._blink_dur > 0:
            prog  = 1.0 - self._blink_dur / 0.13
            blink = max(0.05, abs(math.sin(prog * math.pi)))
        pygame.draw.ellipse(self.screen, WHITE,
            (ex - r_outer, ey - int(r_outer*blink),
             r_outer*2, int(r_outer*2*blink)))
        if blink < 0.15: return
        if self.state == SHY: ly += 10
        pygame.draw.circle(self.screen, iris_col, (ex+lx, ey+ly), r_iris)
        pygame.draw.circle(self.screen, DARK,     (ex+lx, ey+ly), r_pupil)
        pygame.draw.circle(self.screen, WHITE, (ex+lx-8, ey+ly-8), 8)
        pygame.draw.circle(self.screen, WHITE, (ex+lx+6, ey+ly+5), 4)
        if self.state == SURPRISED:
            pygame.draw.circle(self.screen, iris_col, (ex+lx, ey+ly), r_iris+5, 2)
        if self.state == LISTENING:
            prog  = (math.sin(self._t * 4) + 1) / 2
            pygame.draw.circle(self.screen, iris_col,
                (ex, ey), int(r_outer + 5 + prog*7), 2)

    def _draw_eyebrows(self):
        cx = int(self.cx); cy = int(self.cy)
        by = cy - 115
        offsets = {
            HAPPY:      (  0,  0,  0,  0),
            EXCITED:    (-20,-20,-20,-20),
            SAD:        ( 14,-10,-10, 14),
            CONFUSED:   (  0,  0,-20, 12),
            SURPRISED:  (-28,-28,-28,-28),
            ANGRY:      ( 10,-16,-16, 10),
            EMPATHETIC: ( -8, -8, -8, -8),
            THINKING:   (  0,  0,-14, 10),
            SHY:        ( 10, 10, 10, 10),
            CALM:       (  8,  8,  8,  8),
            LISTENING:  ( -4, -4, -4, -4),
        }.get(self.state, (0,0,0,0))
        ld0,ld1,rd0,rd1 = offsets
        thick = 6 if self.state == ANGRY else 5
        pygame.draw.line(self.screen, DARK, (cx-130, by+ld0), (cx-65, by+ld1), thick)
        pygame.draw.line(self.screen, DARK, (cx+65,  by+rd0), (cx+130, by+rd1), thick)

    def _draw_mouth(self):
        cx = int(self.cx); cy = int(self.cy)
        s = self.state; t = self._t
        if self._mouth_open > 0.2:
            h = max(6, int(18 + self._mouth_open*24*abs(math.sin(t*6))))
            pygame.draw.ellipse(self.screen, DARK, (cx-32, cy+55, 64, h))
            return
        if s in (HAPPY, LOVE, EMPATHETIC):
            pygame.draw.arc(self.screen, DARK, (cx-40,cy+40,80,50), math.pi, 0, 5)
        elif s == EXCITED:
            pygame.draw.arc(self.screen, DARK, (cx-48,cy+35,96,58), math.pi, 0, 7)
        elif s in (SAD, ANGRY):
            pygame.draw.arc(self.screen, DARK, (cx-32,cy+65,64,36), 0, math.pi, 5)
        elif s == SURPRISED:
            pygame.draw.ellipse(self.screen, DARK, (cx-18,cy+50,36,30))
        elif s == THINKING:
            for i in range(3):
                pygame.draw.circle(self.screen,
                    DARK if i<=self._dot_phase else GRAY,
                    (cx-20+i*20, cy+70), 6)
        elif s == CALM:
            pygame.draw.arc(self.screen, DARK, (cx-28,cy+46,56,32), math.pi, 0, 3)
        elif s == SHY:
            pygame.draw.arc(self.screen, DARK, (cx-18,cy+52,36,22), math.pi, 0, 3)
        elif s == CONFUSED:
            pts = [(cx-30+i*10, cy+60+int(math.sin(i*1.2+t*3)*7)) for i in range(7)]
            if len(pts)>1: pygame.draw.lines(self.screen, DARK, False, pts, 4)
        else:
            pygame.draw.arc(self.screen, DARK, (cx-26,cy+48,52,28), math.pi, 0, 3)

    def _draw_cheeks(self):
        cx = int(self.cx); cy = int(self.cy); s = self.state
        if s not in (HAPPY, LOVE, SHY, EXCITED, EMPATHETIC): return
        alpha = 160 if s == SHY else (int(100+abs(math.sin(self._t*2))*60) if s==LOVE else 110)
        self._cheek_s.fill((0,0,0,0))
        pygame.draw.ellipse(self._cheek_s, (*CHEEK_COL, alpha), (0,0,72,36))
        self.screen.blit(self._cheek_s, (cx-168, cy+32))
        self.screen.blit(self._cheek_s, (cx+96,  cy+32))

    def _draw_emotion_fx(self, iris_col):
        cx=int(self.cx); cy=int(self.cy); t=self._t; s=self.state
        if s == SAD:
            for i, ex in enumerate((cx-95, cx+95)):
                ty = cy + 20 + (t*(3.0+i*0.4)*40 % 80)
                pygame.draw.ellipse(self.screen, TEAR_COL, (ex-7,int(ty),14,22))
        elif s == LOVE:
            for i in range(5):
                offset=(t*40+i*24)%120; hx=cx-45+i*22; hy=cy-120-offset; r=8
                pygame.draw.circle(self.screen, HEART_COL, (hx-r//2,int(hy)), r)
                pygame.draw.circle(self.screen, HEART_COL, (hx+r//2,int(hy)), r)
                pygame.draw.polygon(self.screen, HEART_COL,
                    [(hx-r,int(hy)),(hx+r,int(hy)),(hx,int(hy+r*1.4))])
        elif s == EXCITED:
            for i in range(6):
                ang=t*2.2+i*(math.pi*2/6); dist=170+math.sin(t*4+i)*15
                sx=cx+int(math.cos(ang)*dist); sy=cy+int(math.sin(ang)*dist)
                pygame.draw.circle(self.screen, SPARKLE_COL, (sx,sy),
                    int(6+math.sin(t*5+i)*3))
        elif s in (EMPATHETIC, CALM, LISTENING):
            spd=3.0 if s==LISTENING else 1.5
            prog=(math.sin(t*spd)+1)/2; r=int(185+prog*25)
            alpha=int(80+prog*80)
            self._overlay.fill((0,0,0,0))
            pygame.draw.circle(self._overlay,(*iris_col,alpha),(cx,cy),r,2)
            self.screen.blit(self._overlay,(0,0))
        elif s == CONFUSED:
            self.screen.blit(self._font_big.render("?",True,iris_col),(cx+145,cy-90))
            self.screen.blit(self._font_md.render("?",True,
                tuple(max(0,c-80) for c in iris_col)),(cx-175,cy-70))
        elif s == ANGRY:
            for i,pts in enumerate([
                ((cx-175,cy-130),(cx-138,cy-85)),
                ((cx+138,cy-130),(cx+175,cy-85))]):
                pulse=int(abs(math.sin(t*8+i))*100)
                pygame.draw.line(self.screen,(255,pulse,pulse),pts[0],pts[1],5)
            # Animated red outline (بدل full-screen surface — أخف بكتير)
            glow_r = int(abs(math.sin(t*6))*3)
            pygame.draw.ellipse(self.screen,(200,0,0),
                (cx-215-glow_r, cy-162-glow_r,
                 430+glow_r*2,  324+glow_r*2), 3)
        elif s == SHY:
            sx=cx+150; sy=int(cy-65+math.sin(t*3)*4)
            pygame.draw.circle(self.screen,TEAR_COL,(sx,sy+10),8)
            pygame.draw.polygon(self.screen,TEAR_COL,
                [(sx-5,sy+10),(sx+5,sy+10),(sx,sy-4)])
        elif s == SURPRISED:
            for i in range(8):
                ang=i*math.pi/4+t*0.3; prog=(math.sin(t*6+i)+1)/2
                r0=175; r1=int(r0+20+prog*20)
                pygame.draw.line(self.screen, iris_col,
                    (cx+int(math.cos(ang)*r0), cy+int(math.sin(ang)*r0)),
                    (cx+int(math.cos(ang)*r1), cy+int(math.sin(ang)*r1)), 2)
        elif s == HAPPY:
            for i in range(4):
                ang=t*0.8+i*(math.pi/2); dist=165+math.sin(t*2+i)*10
                pygame.draw.circle(self.screen,SPARKLE_COL,
                    (cx+int(math.cos(ang)*dist), cy+int(math.sin(ang)*dist)),
                    int(4+math.sin(t*3+i)*2))
        elif s == THINKING:
            for i in range(3):
                r=6+i*4; bx=cx+145+i*(r+8); by=cy-110+i*(-10)
                # بدل Surface جديد كل frame — بنرسم مباشرة بلون يتغير
                alpha_f = 1.0 if i<=self._dot_phase else 0.35
                col = tuple(int(c*alpha_f) for c in iris_col)
                pygame.draw.circle(self.screen, col, (bx, by), r)

    def _draw_listening_indicator(self):
        t=self._t; s=self.state
        ix=60; iy=self.H//2
        active=(s==LISTENING)
        col=MIC_ON if active else MIC_OFF
        body_r=pygame.Rect(ix-14, iy-52, 28, 48)
        pygame.draw.rect(self.screen, col, body_r, border_radius=14)
        if active:
            pulse=int(abs(math.sin(t*4))*60)
            pygame.draw.rect(self.screen,(0,255-pulse,200-pulse),
                body_r.inflate(6,6), 2, border_radius=16)
        pygame.draw.line(self.screen, col, (ix, iy-4), (ix, iy+20), 4)
        pygame.draw.line(self.screen, col, (ix-18,iy+20), (ix+18,iy+20), 4)
        bar_x=ix+30
        for i in range(5):
            phase=t*5+i*0.6
            height=int(8+abs(math.sin(phase))*30) if active else 8
            height=max(4,min(height,40))
            bw=6; bx=bar_x+i*(bw+5); by=iy-height//2
            bar_col=(*MIC_ON,220) if active else (*MIC_OFF,40)
            self._bar_surfs[i].fill((0,0,0,0))
            pygame.draw.rect(self._bar_surfs[i], bar_col,
                (0, 40-height, bw, height), border_radius=3)
            self.screen.blit(self._bar_surfs[i], (bx, by-10))
        label_col=MIC_ON if active else GRAY
        txt=self._font_sm.render("MIC ON" if active else "MIC OFF",True,label_col)
        self.screen.blit(txt,(ix-txt.get_width()//2+20, iy+30))

    def _draw_hud(self, iris_col):
        label=STATUS_LABEL.get(self.state, self.state.upper())
        txt=self._font_sm.render(label, True, iris_col)
        self.screen.blit(txt,(self.W//2-txt.get_width()//2, self.H-40))
        timer=self._font_sm.render(f"SYS {int(self._t):04d}", True, GRAY)
        self.screen.blit(timer,(self.W-timer.get_width()-14, self.H-30))

    def _draw(self):
        self.screen.fill(BG)
        cx=int(self.cx); cy=int(self.cy)
        iris=(int(self._iris_r),int(self._iris_g),int(self._iris_b))
        fw,fh=420,320
        face_r=pygame.Rect(cx-fw//2, cy-fh//2, fw, fh)
        glow_c=FACE_OUTLINE.get(self.state, tuple(max(0,c-130) for c in iris))
        pygame.draw.ellipse(self.screen, glow_c, face_r.inflate(10,10), 3)
        pygame.draw.ellipse(self.screen, FACE_COL, face_r)
        self._draw_cheeks()
        self._draw_eyebrows()
        self._draw_eye(cx-100, cy-42, iris)
        self._draw_eye(cx+100, cy-42, iris)
        self._draw_mouth()
        self._draw_emotion_fx(iris)
        self._draw_listening_indicator()
        self._draw_hud(iris)
        pygame.display.flip()

    def run_loop(self):
        last=time.time()
        while self.running:
            now=time.time(); dt=min(now-last,0.05); last=now
            for event in pygame.event.get():
                if event.type==pygame.QUIT: self.running=False
                if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                    self.running=False
            self._update(dt); self._draw()
            self.clock.tick(20 if self.state==IDLE else 30)
        if self.cam: self.cam.release()
        pygame.quit()
