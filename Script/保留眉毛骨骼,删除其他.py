import bpy

# ============ 配置区 ============
# 需要保留的骨骼名字（可以写多个）
keep_bones = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01"
, "neck_02", "head", "FACIAL_C_FacialRoot"
, "FACIAL_R_ForeheadOut", "FACIAL_R_ForeheadOutA1", "FACIAL_R_ForeheadOutA2", "FACIAL_R_ForeheadOutB1", "FACIAL_R_ForeheadOutB2"
, "FACIAL_R_ForeheadMid", "FACIAL_R_ForeheadMid1" , "FACIAL_R_ForeheadMid2"
, "FACIAL_R_ForeheadIn", "FACIAL_R_ForeheadInA1", "FACIAL_R_ForeheadInA2", "FACIAL_R_ForeheadInA3","FACIAL_R_ForeheadInB1","FACIAL_R_ForeheadInB2"
, "FACIAL_C_Forehead", "FACIAL_C_Forehead1", "FACIAL_C_Forehead2", "FACIAL_C_Forehead3","FACIAL_L_Forehead1","FACIAL_L_Forehead2","FACIAL_L_Forehead3","FACIAL_R_Forehead1","FACIAL_R_Forehead2","FACIAL_R_Forehead3"
, "FACIAL_L_ForeheadOut", "FACIAL_L_ForeheadOutA1", "FACIAL_L_ForeheadOutA2", "FACIAL_L_ForeheadOutB1", "FACIAL_L_ForeheadOutB2"
, "FACIAL_L_ForeheadMid", "FACIAL_L_ForeheadMid1" , "FACIAL_L_ForeheadMid2"
, "FACIAL_L_ForeheadIn", "FACIAL_L_ForeheadInA1", "FACIAL_L_ForeheadInA2", "FACIAL_L_ForeheadInA3","FACIAL_L_ForeheadInB1","FACIAL_L_ForeheadInB2"
]


# 目标骨架对象名字（改成你自己的 Armature 名）
armature_name = "root"
# ================================

# 获取骨架对象
armature = bpy.data.objects.get(armature_name)
if armature is None or armature.type != 'ARMATURE':
    raise ValueError(f"找不到名为 {armature_name} 的骨架对象")

# 切换到编辑模式
bpy.context.view_layer.objects.active = armature
bpy.ops.object.mode_set(mode='EDIT')

edit_bones = armature.data.edit_bones

# 删除不在 keep_bones 列表中的骨骼
for bone in list(edit_bones):
    if bone.name not in keep_bones:
        edit_bones.remove(bone)

# 回到对象模式
bpy.ops.object.mode_set(mode='OBJECT')

print("✅ 处理完成，只保留了指定的骨骼:", keep_bones)
