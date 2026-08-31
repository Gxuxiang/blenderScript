import bpy



selected_bones = bpy.context.selected_editable_bones

index_chains = 0



# 遍历选中的骨骼链


for i, bone in enumerate(selected_bones[0:], start=0):
    
    # 设置骨骼链的最初层级（如果第一根骨骼在骨架中的层级为5，这里改为-4））

    level = 0

    parent_bone = bone.parent

    while parent_bone:

        level += 1

        parent_bone = parent_bone.parent



    if bone.parent not in selected_bones:

        index_chains += 1



    # 设置命名格式
    # pinky
    
    # bigtoe
    # indextoe
    # middletoe
    # ringtoe
    # littletoe
    
    # tongue
    # maxillary
    # jaw
    # head
    # neck
    # spine
    # tail
    
    
    f_name = "tail"
    #bone.name = "{}_{:02d}_{}".format(f_name,i+1,"L")
    bone.name = "{}_{:02d}".format(f_name,i+1)
    #bone.name = "Bones_" + str(index_chains) + "_" + str(level) 作者：STD菜罐 https://www.bilibili.com/read/cv26878980/ 出处：bilibili