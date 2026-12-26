"""python3 settle.py: drops 110 dice into a tray with MuJoCo (pip install mujoco) and writes settled.json, one position and turn for each.

The simulation uses the renderer's units and axes: centimetres, y up. So gravity is 981 along -y, and nothing has to be converted later."""
import json, os
import mujoco, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); COUNT, HALF = 110, 0.8; rng = np.random.default_rng(12)

wall = lambda x, z, a, b: f'<geom type="box" pos="{x} 1.15 {z}" size="{a} 1.45 {b}"/>'      # the tray in make.py, to the millimetre
body = lambda i: (lambda p, q: f'''<body pos="{p[0]:.3f} {p[1]:.3f} {p[2]:.3f}" quat="{q[0]:.4f} {q[1]:.4f} {q[2]:.4f} {q[3]:.4f}"><freejoint/>
    <geom type="box" size="{HALF} {HALF} {HALF}" density="1.2"/></body>''')(
    (rng.uniform(-3.5, 3.5), 3 + 0.75 * i, rng.uniform(-3, 3)), (lambda q: q / np.linalg.norm(q))(rng.normal(size=4)))
model = mujoco.MjModel.from_xml_string(f'''<mujoco>
  <option gravity="0 -981 0" timestep="0.001" integrator="implicitfast" cone="elliptic"/>
  <default><geom friction="0.35 0.01 0.001" solref="0.004 1" solimp="0.95 0.99 0.01" /></default>
  <worldbody><geom type="plane" pos="0 -0.3 0" size="60 60 1" zaxis="0 1 0"/><geom type="box" pos="0 -0.15 0" size="7.6 0.15 6.1"/>
    {wall(-7.4, 0, 0.4, 6)}{wall(7.4, 0, 0.4, 6)}{wall(0, -5.9, 7, 0.4)}{wall(0, 5.9, 7, 0.4)}
    {"".join(body(i) for i in range(COUNT))}</worldbody></mujoco>''')
data = mujoco.MjData(model)
for step in range(12000):
    mujoco.mj_step(model, data)
    if step > 2500 and step % 100 == 0 and np.abs(data.qvel).max() < 0.05: break

dice = [dict(at=data.xpos[i].round(4).tolist(), axes=data.xmat[i].reshape(3, 3).T.round(5).tolist()) for i in range(1, COUNT + 1)]
json.dump(dice, open(HERE + '/settled.json', 'w'))
deep = max([-c.dist for c in data.contact] or [0]); print(f'{data.time:.1f} s, fastest {np.abs(data.qvel).max():.3f} cm/s, deepest overlap {deep:.3f} cm, highest {max(d["at"][1] for d in dice):.1f} cm')
