"""
flip_hit_action_addon.py — Blender 插件版：按动作名称翻转物体变换关键帧

翻转逻辑（与独立脚本 flip_hit_action.py 完全一致）：
  - Location        : 绕首帧位置翻转位移, new = 首帧值 - 原值
                      (首帧归零, 相对位移方向翻转 180°)
  - Rotation Euler Z: 每个关键帧值 + 180°
  - Rotation Quat   : 四元数整体绕 Z 轴 +180° (q_new = Rz(180°) @ q)

用途：修复多人动画里受击者"面对面摆位"导致的根运动(位移)方向反向问题。

安装:
  Blender 顶部菜单 Edit > Preferences > Add-ons > Install... > 选择本文件 > 勾选启用。
使用:
  3D 视图右侧 N 面板 > "Flip Hit" 标签页 > 选择动作 / 勾选选项 > 点击 "Create Flip Action"。
  插件会复制动作并翻转副本，生成一个新动作(默认命名 "<原名>_flip")，原动作保持不变。
  若当前物体正使用源动作，会自动切换绑定到新动作。
  也可在操作搜索框(F3)直接搜 "Create Flip Action"。

注意:
  "创建"模式不会改动原始动作，因此无需"还原"。可对同一源动作多次点击生成不同翻转变体。
  新动作设置了 use_fake_user，避免因未被引用而在保存时被清除。

兼容性: 兼容 Blender 2.8x ~ 5.0 (fcurve 直挂 / 4.4+ Slots / Layers-Strips-Channelbags)。

说明:
  面板选项保存在 Scene 的 PropertyGroup 里(context.scene.flip_hit),
  因此所有控件都是真实场景属性, 可稳定编辑并跨会话记忆。
"""

import bpy
import math
from mathutils import Quaternion

try:
    from bpy_extras import anim_utils
except ImportError:
    anim_utils = None


bl_info = {
    "name": "Flip Hit Action",
    "author": "YJ",
    "version": (1, 5, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Flip Hit",
    "description": "复制动作并翻转副本(位移/欧拉Z/四元数Z180°)生成新动作",
    "category": "Animation",
}


# ---------------------------------------------------------------------------
# 核心逻辑
# ---------------------------------------------------------------------------
def _collect_fcurves(action):
    """跨版本收集动作的全部 fcurve。"""
    out = []

    # 1) 旧版(2.x ~ 4.3)与 4.4 legacy 代理: fcurve 直接挂在 action 上
    if hasattr(action, "fcurves") and action.fcurves:
        return list(action.fcurves)

    # 2) 4.4+ / 5.0: 按 slot 通过官方工具函数拿 channelbag
    if anim_utils is not None and hasattr(action, "slots"):
        for slot in action.slots:
            try:
                cb = anim_utils.action_get_channelbag_for_slot(action, slot)
                if cb:
                    out.extend(cb.fcurves)
            except Exception as e:
                print(f"  [Flip Hit] 警告: 读取 slot '{slot.name}' 的 channelbag 失败: {e}")

    # 3) 兜底: 直接遍历 layers -> strips -> channelbags
    if not out and hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)

    return out


def _flip_location(fcurves, flip_z_axis=True):
    """位移翻转: new = 首帧值 - 原值(首帧归零, 相对位移方向翻转)。返回修改条数。"""
    touched = 0
    for fcu in fcurves:
        if not fcu.data_path.endswith("location"):
            continue
        if not flip_z_axis and fcu.array_index == 2:
            continue
        if not fcu.keyframe_points:
            continue

        # 以本通道首个关键帧的值作为翻转枢轴: 首帧 -> 0(原点)
        pivot = fcu.keyframe_points[0].co[1]
        for kp in fcu.keyframe_points:
            kp.co[1] = pivot - kp.co[1]
            kp.handle_left[1] = pivot - kp.handle_left[1]
            kp.handle_right[1] = pivot - kp.handle_right[1]
        fcu.update()
        touched += 1
    return touched


def _flip_euler_z(fcurves, rot_offset):
    """Euler 旋转 Z 通道加 180°。返回修改条数。"""
    touched = 0
    for fcu in fcurves:
        if fcu.data_path.endswith("rotation_euler") and fcu.array_index == 2:
            for kp in fcu.keyframe_points:
                kp.co[1] += rot_offset
                kp.handle_left[1] += rot_offset
                kp.handle_right[1] += rot_offset
            fcu.update()
            touched += 1
    return touched


def _flip_quaternion(fcurves, rot_offset):
    """Quaternion 旋转整体绕 Z 轴旋转 rot_offset(弧度): q_new = Rz(rot_offset) @ q。返回修改帧数。

    注意：必须按 data_path(骨骼/物体)分组，否则多骨骼架的 w/x/y/z 四条通道会串到一起。
    """
    h = rot_offset * 0.5
    rot = Quaternion((math.cos(h), 0.0, 0.0, math.sin(h)))

    # 按 data_path 分组: 每个骨骼(或物体)有独立的 w,x,y,z 四条曲线
    by_path = {}
    for f in fcurves:
        if f.data_path.endswith("rotation_quaternion"):
            by_path.setdefault(f.data_path, {})[f.array_index] = f

    total = 0
    for path, by_index in by_path.items():
        if len(by_index) < 4 or any(i not in by_index for i in range(4)):
            continue

        # 各通道的 帧->keyframe 映射
        frames = {i: {kp.co[0]: kp for kp in by_index[i].keyframe_points} for i in range(4)}

        # 所有出现过的帧(并集, 排序) —— 避免某条通道只在部分帧有关键帧导致漏帧
        all_frames = set()
        for i in range(4):
            all_frames.update(frames[i].keys())
        all_frames = sorted(all_frames)

        # 两遍处理: 先用原始值算翻转结果, 再统一写回, 避免中间值互相干扰
        results = {}
        for frame in all_frames:
            comps = [frames[i][frame].co[1] if frame in frames[i]
                     else by_index[i].evaluate(frame) for i in range(4)]
            results[frame] = rot @ Quaternion(comps)

        count = 0
        for frame, qn in results.items():
            wrote = False
            for i in range(4):
                if frame in frames[i]:
                    frames[i][frame].co[1] = qn[i]  # Quaternion 索引: 0=w, 1=x, 2=y, 3=z
                    wrote = True
            if wrote:
                count += 1

        for fcu in by_index.values():
            fcu.update()
        total += count
    return total


def create_flip_action(source_name, flip_z_axis=True, rot_z_offset_deg=180.0):
    """复制源动作并在副本上翻转物体变换关键帧，返回 (新动作, 修改条数)。"""
    action = bpy.data.actions.get(source_name)
    if action is None:
        raise ValueError(f"找不到动作: {source_name}")

    # 复制源动作(含全部曲线/slot), 原动作保持不变
    new_action = action.copy()
    new_action.name = f"{source_name}_flip"
    new_action.use_fake_user = True  # 避免未被引用时被清除

    fcurves = _collect_fcurves(new_action)
    print(f"[Blender {bpy.app.version_string}] 源动作 '{source_name}' -> 新动作 '{new_action.name}'")
    print("  " + ", ".join(f"{f.data_path}[{f.array_index}]" for f in fcurves) or "  （无）")

    rot_offset = math.radians(rot_z_offset_deg)
    n = 0
    n += _flip_location(fcurves, flip_z_axis)
    n += _flip_euler_z(fcurves, rot_offset)
    n += _flip_quaternion(fcurves, rot_offset)
    return new_action, n


# ---------------------------------------------------------------------------
# 设置 (存在 Scene 上, 面板控件绑定到这里)
# ---------------------------------------------------------------------------
class FLIP_Settings(bpy.types.PropertyGroup):
    action_name: bpy.props.StringProperty(
        name="动作",
        description="要复制并翻转的源 Action",
        default="",
    )
    flip_z_axis: bpy.props.BoolProperty(
        name="翻转 Z 位置",
        description="是否同时翻转 Location 的 Z 通道(关闭则保留 Z 位移)",
        default=True,
    )
    rot_z_offset_deg: bpy.props.FloatProperty(
        name="旋转偏移(°)",
        description="Rotation 绕 Z 轴旋转的偏移角度, 默认 180°",
        default=180.0,
        min=-360.0,
        max=360.0,
    )


# ---------------------------------------------------------------------------
# 操作符
# ---------------------------------------------------------------------------
class FLIP_OT_hit_action(bpy.types.Operator):
    """复制动作并翻转, 生成新动作"""
    bl_idname = "object.flip_hit_action"
    bl_label = "Create Flip Action"
    bl_description = "复制动作并翻转副本(位移/欧拉Z/四元数Z180°)生成新动作"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        # 未选择动作时按钮不可用(置灰)
        s = getattr(context.scene, "flip_hit", None)
        return bool(s and s.action_name and s.action_name.strip())

    def execute(self, context):
        s = context.scene.flip_hit
        action_name = s.action_name.strip()
        if not action_name:
            self.report({'ERROR'}, "请先选择一个动作。")
            return {'CANCELLED'}

        try:
            new_action, n = create_flip_action(action_name, s.flip_z_axis, s.rot_z_offset_deg)
        except ValueError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}

        # 若当前物体正使用源动作, 自动切换到新动作
        obj = context.active_object
        if obj and obj.animation_data and obj.animation_data.action:
            if obj.animation_data.action.name == action_name:
                obj.animation_data.action = new_action

        self.report({'INFO'},
                    f"已创建动作 '{new_action.name}', 共修改 {n} 条。原动作 '{action_name}' 未改动。")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# 面板 (3D 视图右侧 N 面板)
# ---------------------------------------------------------------------------
class FLIP_PT_hit_action(bpy.types.Panel):
    """Flip Hit 动作翻转面板"""
    bl_label = "Flip Hit Action"
    bl_idname = "OBJECT_PT_flip_hit_action"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Flip Hit"

    def draw(self, context):
        layout = self.layout
        s = context.scene.flip_hit

        # 动作选择：下拉可搜索动作名
        layout.prop_search(s, "action_name", bpy.data, "actions", text="动作")

        layout.separator()
        layout.prop(s, "flip_z_axis")
        layout.prop(s, "rot_z_offset_deg")

        layout.separator()
        layout.label(text="位移: 首帧归零 + 翻转", icon='INFO')
        layout.label(text="旋转: 欧拉Z/四元数绕Z 180°", icon='INFO')
        layout.label(text="原动作保持不变, 生成新动作", icon='COPY_ID')

        layout.separator()
        if not s.action_name or not s.action_name.strip():
            layout.label(text="请先选择一个动作", icon='ERROR')
        layout.operator(FLIP_OT_hit_action.bl_idname, text="Create Flip Action")


# ---------------------------------------------------------------------------
# 注册
# ---------------------------------------------------------------------------
CLASSES = (
    FLIP_Settings,
    FLIP_OT_hit_action,
    FLIP_PT_hit_action,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.flip_hit = bpy.props.PointerProperty(type=FLIP_Settings)


def unregister():
    del bpy.types.Scene.flip_hit
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
