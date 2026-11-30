#!/usr/bin/env python3
"""1.21.1 custom payload networking, common side.  Usage: 19_networking.py <repo-root>

1.21 has no (ResourceLocation, FriendlyByteBuf) custom payload packets any more: a packet carries a CustomPacketPayload whose
type must be registered by the loader, and the packet classes moved to net.minecraft.network.protocol.common.
The mod only ever sends two ids (messagec2s, messages2c) and puts the real message name in the first vararg, so:
  * RoundaboutPayloads.C2S / .S2C are the two payload types.  Their codecs write the vararg signature + values with
    ModNetworking's encoders, and decode straight back to Object[] (the play codec's buffer is a RegistryFriendlyByteBuf,
    which is also what ItemStack encoding needs).
  * ModNetworking.send builds those payloads.  ModNetworking.handleC2S / handleS2C are the entry points for the loaders'
    receivers.  The two handleCustomPayload mixins are gone (the vanilla methods they hooked no longer exist).
  * FriendlyByteBuf::readX method references became lambdas (they are ambiguous against the new ByteBuf overloads) and
    ItemStack goes through ItemStack.OPTIONAL_STREAM_CODEC.
Loader work still to do: register both payload types and a receiver for each (see MIGRATION.md).
Safe to re-run.
"""
import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
J = os.path.join(ROOT, "common/src/main/java")
changed = set()


def path(rel):
    return os.path.join(J, rel)


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    changed.add(os.path.relpath(p, ROOT))


def add_import(s, imp):
    line = f"import {imp};"
    if line in s:
        return s
    m = re.search(r"^import ", s, re.M)
    return s[:m.start()] + line + "\n" + s[m.start():]


PAYLOADS = '''package net.zetalasis.networking.packet.impl;

import net.hydra.jojomod.Roundabout;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** The two custom payload types the mod sends. Loaders must register both (play phase) and route received ones to
 *  ModNetworking.handleC2S / handleS2C. The ids match the old per-class names (messagec2s / messages2c). */
public final class RoundaboutPayloads {
    private RoundaboutPayloads() {}

    public record C2S(Object[] args) implements CustomPacketPayload {
        public static final Type<C2S> TYPE = new Type<>(Roundabout.location("messagec2s"));
        public static final StreamCodec<RegistryFriendlyByteBuf, C2S> CODEC = StreamCodec.of(
                (FriendlyByteBuf buf, C2S payload) -> ModNetworking.writeVArgs(buf, payload.args),
                (FriendlyByteBuf buf) -> new C2S(ModNetworking.decodeBufferToVArgs(buf)));

        @Override
        public Type<C2S> type() {
            return TYPE;
        }
    }

    public record S2C(Object[] args) implements CustomPacketPayload {
        public static final Type<S2C> TYPE = new Type<>(Roundabout.location("messages2c"));
        public static final StreamCodec<RegistryFriendlyByteBuf, S2C> CODEC = StreamCodec.of(
                (FriendlyByteBuf buf, S2C payload) -> ModNetworking.writeVArgs(buf, payload.args),
                (FriendlyByteBuf buf) -> new S2C(ModNetworking.decodeBufferToVArgs(buf)));

        @Override
        public Type<S2C> type() {
            return TYPE;
        }
    }
}
'''

HANDLERS = '''
    /** Server-side entry point. The loader's C2S receiver calls this on the server thread. */
    public static void handleC2S(ServerGamePacketListenerImpl handler, Object[] vargs) {
        AbstractBaseC2SPacket p = getC2S(RoundaboutPayloads.C2S.TYPE.id());
        if (p == null) {
            return;
        }
        ServerPlayer sender = handler.player;
        p.handle(new PacketArgsC2S(sender.server, sender, handler, vargs), new FriendlyByteBuf(Unpooled.EMPTY_BUFFER));
    }

    /** Client-side entry point. The loader's S2C receiver calls this on the client thread. */
    public static void handleS2C(ClientPacketListener listener, Object[] vargs) {
        AbstractBaseS2CPacket p = getS2C(RoundaboutPayloads.S2C.TYPE.id());
        if (p == null) {
            return;
        }
        p.handle(new PacketArgsS2C(Minecraft.getInstance(), listener, vargs), new FriendlyByteBuf(Unpooled.EMPTY_BUFFER));
    }

    private static RegistryFriendlyByteBuf asRegistryBuf(FriendlyByteBuf buf) {
        if (buf instanceof RegistryFriendlyByteBuf registryBuf) {
            return registryBuf;
        }
        throw new IllegalStateException("ItemStack arguments need a play payload buffer, which carries registry access");
    }
'''

# --- payload types --------------------------------------------------------------------------------------------
pp = path("net/zetalasis/networking/packet/impl/RoundaboutPayloads.java")
if not os.path.exists(pp):
    write(pp, PAYLOADS)

# --- ModNetworking --------------------------------------------------------------------------------------------
p = path("net/zetalasis/networking/packet/impl/ModNetworking.java")
s = read(p)
o = s
s = s.replace("net.minecraft.network.protocol.game.ClientboundCustomPayloadPacket", "net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket")
s = s.replace("net.minecraft.network.protocol.game.ServerboundCustomPayloadPacket", "net.minecraft.network.protocol.common.ServerboundCustomPayloadPacket")
s = re.sub(r"(DECODERS\.put\([\w.]+\.class, )FriendlyByteBuf::(\w+)\);", r"\1buf -> buf.\2());", s)
s = s.replace("DECODERS.put(ItemStack.class, buf -> buf.readItem());",
              "DECODERS.put(ItemStack.class, buf -> ItemStack.OPTIONAL_STREAM_CODEC.decode(asRegistryBuf(buf)));")
s = s.replace("ENCODERS.put(ItemStack.class, (buf, o) -> buf.writeItem((ItemStack) o));",
              "ENCODERS.put(ItemStack.class, (buf, o) -> ItemStack.OPTIONAL_STREAM_CODEC.encode(asRegistryBuf(buf), (ItemStack) o));")
s = s.replace("con.send(new ServerboundCustomPayloadPacket(buildFromClassName(packetType.getClass()), createBufferFromVArgs(args)));",
              "con.send(new ServerboundCustomPayloadPacket(new RoundaboutPayloads.C2S(args)));")
s = re.sub(r"con\.send\(new ClientboundCustomPayloadPacket\(\s*buildFromClassName\(packetType\.getClass\(\)\),\s*createBufferFromVArgs\(args\)\s*\)\);",
           "con.send(new ClientboundCustomPayloadPacket(new RoundaboutPayloads.S2C(args)));", s)
s = re.sub(r"    private static FriendlyByteBuf createBufferFromVArgs\(Object\.\.\. args\) \{.*?\n        return buf;\n    \}\n",
           "    /** Writes the signature, then each value. Used by the payload codecs. */\n"
           "    public static void writeVArgs(FriendlyByteBuf buf, Object... args) {\n"
           "        buf.writeUtf(generateSignature(args));\n\n"
           "        for (Object arg : args) {\n"
           "            encodeValue(buf, arg);\n"
           "        }\n"
           "    }\n", s, flags=re.S)
if "handleC2S" not in s:
    i = s.rindex("}")
    s = s[:i].rstrip() + "\n" + HANDLERS + "}\n"
for imp in ("net.minecraft.client.Minecraft", "net.minecraft.client.multiplayer.ClientPacketListener",
            "net.minecraft.network.RegistryFriendlyByteBuf", "net.minecraft.server.network.ServerGamePacketListenerImpl",
            "net.zetalasis.networking.packet.api.args.c2s.PacketArgsC2S", "net.zetalasis.networking.packet.api.args.s2c.PacketArgsS2C"):
    s = add_import(s, imp)
if s != o:
    write(p, s)

# --- listener mixins ------------------------------------------------------------------------------------------
p = path("net/hydra/jojomod/mixin/networking/ZServerGamePacketListenerImpl.java")
s = read(p)
o = s
s = re.sub(r'\n    @Inject\(method = "handleCustomPayload".*?(?=\n    @Override\n    public @Nullable Connection)', "", s, flags=re.S)
s = s.replace("import net.minecraft.network.protocol.game.ServerboundCustomPayloadPacket;\n", "")
if s != o:
    write(p, s)

p = path("net/hydra/jojomod/mixin/networking/ZClientGamePacketListener.java")
if os.path.exists(p):
    os.remove(p)
    changed.add(os.path.relpath(p, ROOT))
mj = os.path.join(ROOT, "common/src/main/resources/roundabout.mixins.json")
s = read(mj)
o = s
s = re.sub(r'[ \t]*"networking\.ZClientGamePacketListener",\r?\n', "", s)
if s != o:
    write(mj, s)

for rel in ("net/zetalasis/networking/packet/impl/ModNetworking.java", "net/hydra/jojomod/mixin/networking/ZServerGamePacketListenerImpl.java"):
    for m in re.finditer(r".*(createBufferFromVArgs|protocol\.game\.(Client|Server)boundCustomPayload|getIdentifier|getData\(\)).*", read(path(rel))):
        print(f"  left over: {rel}: {m.group(0).strip()[:110]}")
print(f"19_networking: {len(changed)} files changed")
