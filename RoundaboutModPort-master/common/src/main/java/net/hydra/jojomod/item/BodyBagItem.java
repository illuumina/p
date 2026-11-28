package net.hydra.jojomod.item;

import net.hydra.jojomod.item.component.ModDataComponents;
import java.util.HashMap;
import java.util.Map;
import net.hydra.jojomod.client.ClientUtil;
import net.hydra.jojomod.entity.corpses.FallenMob;
import net.hydra.jojomod.entity.corpses.FallenZombie;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

public class BodyBagItem extends Item {
    public BodyBagItem(Properties $$0) {
        super($$0);
    }

    public static int bodyLimit = 16;
    @Override
    public InteractionResultHolder<ItemStack> use(Level $$0, Player $$1, InteractionHand $$2) {
        ItemStack $$3 = $$1.getItemInHand($$2);
        if ($$0.isClientSide) {
            ClientUtil.openCorpseBag($$3);
        }
         return InteractionResultHolder.pass($$3);
    }

    public boolean fillWithBody(ItemStack stack, FallenMob fm){
        if (stack.getItem() instanceof BodyBagItem BBI){

            if (stack.is(ModItems.CREATIVE_BODY_BAG)){
                return true;
            }
            int bodyCount;
            String str = fm.getData();
            bodyCount = getCorpses(stack, str);
            bodyCount++;
            if (bodyCount <= bodyLimit){
                setCorpses(stack, str, bodyCount);
                return true;
            }
        }
        return false;
    }

    public static int getCorpses(ItemStack stack, String corpse) {
        return stack.getOrDefault(ModDataComponents.BODY_BAG_CORPSES, Map.<String, Integer>of()).getOrDefault(corpse, 0);
    }

    public static void setCorpses(ItemStack stack, String corpse, int count) {
        Map<String, Integer> corpses =
                new HashMap<>(stack.getOrDefault(ModDataComponents.BODY_BAG_CORPSES, Map.<String, Integer>of()));
        corpses.put(corpse, count);
        stack.set(ModDataComponents.BODY_BAG_CORPSES, Map.copyOf(corpses));
    }

}
