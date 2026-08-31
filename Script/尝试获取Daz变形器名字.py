import bpy
import os

target_obj_name = 'Genesis 8.1 Female'
tobj = bpy.data.objects[target_obj_name]



    
    


#print("\n\n\n\n\n\n\n")

#a = bpy.data.shape_keys["Genesis 8.1 Female Mesh:KEYS"].key_blocks
##print(a)
#b = bpy.data.objects["Genesis 8.1 Female"]["PHMBrowDepth"]

##print(a.name)

#for i in a:
#    print(i)

#for i in dir(b):
#    print(i)

#print(tobj.children[0].DazMorphCats)
print("\n\n\n\n\n\n\n")
c =  tobj.children[1]

for i in dir(tobj):
    print(i+":\t\t",getattr(tobj, i))
#os.system('cls')


# Get Data in obj ,not in mesh , DazHead
for i in tobj.DazHead:
    print("\n")
    #print(i.morphset)
    #print(i.category)
    print(i.name)
    #print(i.bodypart)
    print(i.text)
#    print(i.__dict__)
#    print(dir(i))
#    print(i.__module__)
#    