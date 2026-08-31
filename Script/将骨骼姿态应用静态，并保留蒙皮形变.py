import bpy
import bmesh

saved_mesh_shape = []

# 保存网格数据
def save_mesh_shape(obj_name):
    global saved_mesh_shape
    obj = bpy.data.objects.get(obj_name)
    if not obj:
        print(f"对象 '{obj_name}' 不存在！")
        return
    if obj.type != 'MESH':
        print("对象不是网格类型！")
        return

    bpy.ops.object.mode_set(mode='OBJECT')

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    tmp_mesh = eval_obj.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    if not tmp_mesh:
        print("无法获取评估网格！")
        return

    saved_mesh_shape = [v.co.copy() for v in tmp_mesh.vertices]
    eval_obj.to_mesh_clear()

    print("保存网格数据")

# 修改网格数据
def update_mesh_shape(obj_name):
    global saved_mesh_shape
    obj = bpy.data.objects.get(obj_name)
    if not obj:
        print(f"对象 '{obj_name}' 不存在！")
        return

    # 确保目标网格对象是活动对象并且已被选中
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    
    # 先切换到 Object 模式，再切换到 Edit 模式
    if bpy.ops.object.mode_set.poll():
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.mode_set(mode='EDIT')

    # 检查是否成功切换到编辑模式
    if bpy.context.object.mode != 'EDIT':
        print("错误：网格没有处于编辑模式。")
        return

    # 获取 BMesh 数据
    bm = bmesh.from_edit_mesh(obj.data)

    # 确保当前网格顶点数量与保存的数据匹配
    if len(bm.verts) != len(saved_mesh_shape):
        print("保存的网格顶点数量与当前网格不匹配！")
        bpy.ops.object.mode_set(mode='OBJECT')
        return

    # 更新每个顶点的坐标
    for vert, saved_co in zip(bm.verts, saved_mesh_shape):
        vert.co = saved_co

    # 更新编辑网格数据
    bmesh.update_edit_mesh(obj.data, loop_triangles=True, destructive=False)
    bpy.context.view_layer.update()

# 使用示例
mesh_obj_name = "a"       # 替换为你的网格对象名称
armature_name = "root"    # 替换为你的骨骼对象名称

save_mesh_shape(mesh_obj_name)
update_mesh_shape(mesh_obj_name)

armature_obj = bpy.data.objects.get(armature_name)
if armature_obj:
    bpy.context.view_layer.objects.active = armature_obj
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
else:
    print(f"对象 '{armature_name}' 不存在！")
