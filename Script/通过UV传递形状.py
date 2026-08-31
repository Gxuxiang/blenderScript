import bpy
import bmesh

def transfer_shape_by_uv(source_obj, target_obj):
    # 确保所选物体是 Mesh 类型
    if source_obj.type != 'MESH' or target_obj.type != 'MESH':
        print("错误：两个对象都必须是“MESH”类型")
        return

    # 获取源对象和目标对象的网格数据
    source_mesh = source_obj.data
    target_mesh = target_obj.data
    
    # 确保两者都有 UV 数据
    if not source_mesh.uv_layers.active or not target_mesh.uv_layers.active:
        print("错误：两个对象都必须具有UV贴图。")
        return

    # 获取源对象和目标对象的 UV 数据
    source_uv_layer = source_mesh.uv_layers.active.data
    target_uv_layer = target_mesh.uv_layers.active.data

    # 创建 BMesh 用于对网格数据进行操作
    source_bm = bmesh.new()
    target_bm = bmesh.new()
    source_bm.from_mesh(source_mesh)
    target_bm.from_mesh(target_mesh)

    # 创建字典：UV 坐标到源顶点位置的映射
    uv_to_source_vert = {}
    for face in source_bm.faces:
        for loop in face.loops:
            uv_coords = tuple(source_uv_layer[loop.index].uv)
            uv_to_source_vert[uv_coords] = loop.vert.co

    # 将源的形状应用到目标
    for face in target_bm.faces:
        for loop in face.loops:
            uv_coords = tuple(target_uv_layer[loop.index].uv)
            if uv_coords in uv_to_source_vert:
                loop.vert.co = uv_to_source_vert[uv_coords]

    # 更新目标网格数据
    target_bm.to_mesh(target_mesh)
    target_bm.free()
    source_bm.free()

    print("形状转换完成！")

# 用法：
# 先选择复制形状的物体，再选择改变形状的物体
selected_objects = bpy.context.selected_objects

# 将选中的两个物体分别作为源和目标
target,source = selected_objects

transfer_shape_by_uv(source, target)

