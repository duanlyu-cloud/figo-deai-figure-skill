"""Deterministic numerical cases. Parameters, states, outputs and conventions are public."""
import argparse
import heapq
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


def field(u, v):
    """A smooth dimensionless field on [0,1]². Top-left origin."""
    z = .16*np.sin(10*u+3*v) + .09*np.sin(22*v-5*u) + .05*np.cos(16*u+17*v)
    for a, b, w, h, amp in ((.13,.27,.18,.12,.93), (.38,.82,.10,.34,.91), (.56,.28,.11,.25,.94),
                             (.80,.78,.16,.15,.80), (.93,.05,.15,.16,.70), (.04,.98,.23,.14,.90)):
        z = z + amp*np.exp(-((u-a)/w)**2-((v-b)/h)**2)
    return np.clip((z+.27)/1.51, 0, 1)


def astar(cost, start, goal, blocked, use_heuristic=True):
    """Eight-neighbor A* with midpoint-averaged cell costs and no diagonal corner cutting."""
    ny, nx = cost.shape
    def ok(x, y):
        return 0 <= x < nx and 0 <= y < ny and (x, y) not in blocked
    if not ok(*start) or not ok(*goal) or np.min(cost) < 1:
        raise ValueError("Invalid endpoints or cost lower bound")
    queue, distance, parent, closed = [(0., 0., start)], {start: 0.}, {}, set()
    while queue:
        _, g, pt = heapq.heappop(queue)
        if pt in closed:
            continue
        closed.add(pt)
        if pt == goal:
            path = [pt]
            while path[-1] != start:
                path.append(parent[path[-1]])
            return dict(path=path[::-1], cost=g, expanded=sorted(closed))
        x, y = pt
        for dx, dy in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            u, v = x+dx, y+dy
            if not (ok(u,v) and ok(x,v) and ok(u,y)):
                continue
            val = g + math.hypot(dx,dy)*.5*(cost[y,x]+cost[v,u])
            if val < distance.get((u,v), math.inf):
                distance[u,v], parent[u,v] = float(val), pt
                h = math.dist((u,v), goal) if use_heuristic else 0.
                heapq.heappush(queue, (val+h, float(val), (u,v)))
    raise ValueError("No feasible path")


def scene():
    x, y = np.meshgrid(np.arange(120), np.arange(80))
    height = field((x+.5)/120, (y+.5)/80)
    costs = 1 + 9*height**2
    start, goal = (6,62), (112,13)
    before = astar(costs, start, goal, set())
    cx, cy = before["path"][len(before["path"])//2]
    radius = 14
    blocked = {(int(i), int(j)) for j,i in zip(*np.where((x-cx)**2+(y-cy)**2 <= radius**2))}
    after = astar(costs, start, goal, blocked)
    return dict(start=start, goal=goal, cost_grid=costs, disk=[cx,cy,radius], before=before, after=after)


def control():
    """Receding horizon with a constant input over H steps and a measured disturbance residual."""
    a, b, horizon, penalty, gain = .88, .2, 8, .06, .48
    choices = np.linspace(-1,1,41)
    x, d = 0., 0.
    history = []
    for k in range(62):
        target = .85 if k < 34 else .24
        bias = -.085 if 14 <= k < 45 else 0.
        predictions = [np.full(len(choices), x)]
        for _ in range(horizon):
            predictions.append(a*predictions[-1]+b*choices+d)
        trajectories = np.stack(predictions, axis=1)
        losses = np.sum((trajectories[:,1:]-target)**2, axis=1)+horizon*penalty*choices**2
        i = int(np.argmin(losses))
        u = float(choices[i])
        nxt = a*x+b*u+bias
        residual = nxt-a*x-b*u
        history.append(dict(k=k, x=x, target=target, d=d, actual_bias=bias, u=u, next=nxt, residual=residual))
        if k == 34:
            fan = dict(step=k, horizon=horizon, candidates=trajectories, chosen=i, losses=losses)
        x, d = nxt, d+gain*(residual-d)
    return dict(a=a, b=b, penalty=penalty, gain=gain, choices=choices, fan=fan, history=history)


def intermittent():
    """Scalar Kalman example. Observations are deliberately absent in the central interval."""
    rng = np.random.default_rng(13)
    mean, var, q, r = 0., .02, .006, .018
    trace = []
    for k in range(50):
        var += q
        z = None if 15 <= k < 29 else float(np.sin(k/8)+rng.normal(0,math.sqrt(r)))
        if z is not None:
            gain = var/(var+r)
            mean += gain*(z-mean)
            var *= 1-gain
        trace.append(dict(k=k, observation=z, mean=mean, sigma=math.sqrt(var)))
    return dict(seed=13, q=q, r=r, history=trace)


def harris():
    """Harris response on the unmodified CC0 test frame. Keep local maxima in a 13×13 window."""
    photo = Path(__file__).resolve().parent/"data"/"camera.png"
    with Image.open(photo) as frame:
        pixels = np.asarray(frame, dtype=float)/255
    dy, dx = np.gradient(pixels)
    def window(x):
        sums = np.pad(x, 2, mode="reflect")
        sat = np.pad(sums, ((1,0),(1,0))).cumsum(0).cumsum(1)
        return (sat[5:,5:] - sat[:-5,5:] - sat[5:,:-5] + sat[:-5,:-5])/25
    a, b, c = window(dx*dx), window(dx*dy), window(dy*dy)
    score = a*c-b*b-.04*(a+c)**2
    candidates = []
    for y,x in np.argwhere(score > .01*score.max()):
        if 6 <= x < 506 and 6 <= y < 506 and score[y,x] == score[y-6:y+7,x-6:x+7].max():
            candidates.append((int(x),int(y),float(score[y,x])))
    candidates.sort(key=lambda p: -p[2])
    return dict(frame="data/camera.png", k=.04, moment_width=5, peak_width=13,
                threshold=.01*float(score.max()), peaks=candidates, shown=24)


def lora():
    """Fit a rank-2 adjustment on a small synthetic linear problem. No pretrained weights."""
    rng = np.random.default_rng(41)
    n, m, r = 12, 8, 2
    base = rng.normal(size=(m,n))*.18
    target = base + (rng.normal(size=(m,r)) @ rng.normal(size=(r,n)))*.085
    inputs = rng.normal(size=(n,64))
    x = rng.normal(size=n)
    a = rng.normal(size=(r,n))*.12
    b = np.zeros((m,r))
    initial = a.copy()
    losses = []
    # 0.5 * mean squared vector error. alpha/r = 1. Simultaneous A and B updates.
    for step in range(121):
        err = (base + b@a - target) @ inputs
        losses.append(float(.5*np.sum(err**2)/inputs.shape[1]))
        if step < 120:
            grad = err @ inputs.T / inputs.shape[1]
            a, b = a - .30*(b.T @ grad), b - .30*(grad @ a.T)
    return dict(seed=41, rank=r, scale=1., steps=120, learning_rate=.30, x=x, X=inputs, W0=base,
                target=target, initial_A=initial, A=a, B=b, losses=losses, base_y=base@x,
                update_y=b@(a@x), y=(base+b@a)@x)


def run(out):
    payload = dict(disclosure="A*, control, Kalman and LoRA use synthetic inputs. Harris uses a CC0 photograph. No benchmark claims.",
                   astar=scene(), mpc=control(), kalman=intermittent(), harris=harris(), lora=lora())
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf8") as f:
        json.dump(payload, f, default=lambda a: a.tolist(), allow_nan=False, separators=(",", ":"))
    print(f"Saved five numerical examples to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    run(parser.parse_args().output)
