// Formal Equivalence Proof for finals_v8 VIMacU VDOT CSA Reduction & Offset-Binary Logic
// Proves bit-exact equivalence across ALL unconstrained 2^(128+128+256+32) input combinations
// for all 5 VDOT instructions x {SEW=8, SEW=16} (7 legal modes).

module csa3to2 #(parameter W = 32) (
  input  wire [W-1:0] a,
  input  wire [W-1:0] b,
  input  wire [W-1:0] c,
  output wire [W-1:0] s,
  output wire [W-1:0] cy
);
  assign s  = a ^ b ^ c;
  assign cy = {((a & b) | (b & c) | (a & c)) & {{(W-1){1'b1}}}, 1'b0};
endmodule

// Arithmetic datapath model mirroring of VIMacU.scala (finals_v8, VLEN=128, nLow=8, hiW=19)
module vdot_csa_rtl (
  input  wire [2:0]   mode,       // 0=vdot.vv(e8), 1=vdot.acc(e8), 2=vdot2.vv(e8), 3=vdot16.vv(e8), 4=vdot16.acc(e8), 5=vdot16.vv(e16), 6=vdot16.acc(e16)
  input  wire [127:0] lowRawE8,   // 8 x 16-bit signed products
  input  wire [127:0] highRawE8,  // 8 x 16-bit signed products
  input  wire [255:0] e16Raw,     // 8 x 32-bit signed products
  input  wire [31:0]  outOldVd,   // old_vd[31:0]
  output wire [63:0]  vdotRes64   // {hi32, lo32} (upper 64 bits always 0)
);
  wire outIsVdotCore  = (mode == 3'd0);
  wire outIsVdotAcc   = (mode == 3'd1);
  wire outIsVdot2     = (mode == 3'd2);
  wire outIsVdot16    = (mode == 3'd3) || (mode == 3'd5);
  wire outIsVdot16Acc = (mode == 3'd4) || (mode == 3'd6);
  wire isE8           = (mode <= 3'd4);
  wire isE16          = (mode == 3'd5) || (mode == 3'd6);
  wire outIsVdot      = (mode <= 3'd6);

  wire use16      = outIsVdot16 || outIsVdot16Acc;
  wire useAcc     = outIsVdotAcc || outIsVdot16Acc;
  wire is16E16    = use16 && isE16;
  wire highNeedE8 = (use16 || outIsVdot2) && isE8;
  wire enE8       = outIsVdot && isE8;
  wire enHi16     = use16 && isE8;

  // Shared 32-bit terms (8 terms)
  wire [31:0] sh [0:7];
  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : gen_sh
      wire [15:0] raw16 = lowRawE8[16*i +: 16];
      wire [31:0] tE16  = e16Raw[32*i +: 32];
      wire tE8Sign      = enE8 & raw16[15];
      wire [15:0] hi16  = is16E16 ? tE16[31:16] : {16{tE8Sign}};
      wire [15:0] lo16  = is16E16 ? tE16[15:0]  : (enE8 ? raw16 : 16'd0);
      assign sh[i] = {hi16, lo16};
    end
  endgenerate

  // accTerm32 with -2^18 bias folded into upper 14 bits
  wire [31:0] accRaw32  = useAcc ? outOldVd : 32'd0;
  wire [13:0] accHiDec  = accRaw32[31:18] - 14'd1;
  wire [31:0] accTerm32 = {enHi16 ? accHiDec : accRaw32[31:18], accRaw32[17:0]};

  // Main 9->6->4->3->2 CSA tree (32-bit)
  wire [31:0] m1_s0, m1_c0, m1_s1, m1_c1, m1_s2, m1_c2;
  csa3to2 #(32) u_m1_0(sh[0], sh[1], sh[2], m1_s0, m1_c0);
  csa3to2 #(32) u_m1_1(sh[3], sh[4], sh[5], m1_s1, m1_c1);
  csa3to2 #(32) u_m1_2(sh[6], sh[7], accTerm32, m1_s2, m1_c2);

  wire [31:0] m2_s0, m2_c0, m2_s1, m2_c1;
  csa3to2 #(32) u_m2_0(m1_s0, m1_c0, m1_s1, m2_s0, m2_c0);
  csa3to2 #(32) u_m2_1(m1_c1, m1_s2, m1_c2, m2_s1, m2_c1);

  wire [31:0] m3_s0, m3_c0;
  csa3to2 #(32) u_m3_0(m2_s0, m2_c0, m2_s1, m3_s0, m3_c0);

  wire [31:0] mainS32, mainC32;
  csa3to2 #(32) u_m4_0(m3_s0, m3_c0, m2_c1, mainS32, mainC32);

  // High-half 19-bit unsigned offset-binary CSA tree (8->6->4->3->2)
  wire [18:0] ht [0:7];
  generate
    for (i = 0; i < 8; i = i + 1) begin : gen_ht
      wire [15:0] raw16    = highRawE8[16*i +: 16];
      wire [15:0] biased16 = {~raw16[15], raw16[14:0]};
      assign ht[i] = highNeedE8 ? {3'd0, biased16} : 19'd0;
    end
  endgenerate

  wire [18:0] h1_s0, h1_c0, h1_s1, h1_c1;
  csa3to2 #(19) u_h1_0(ht[0], ht[1], ht[2], h1_s0, h1_c0);
  csa3to2 #(19) u_h1_1(ht[3], ht[4], ht[5], h1_s1, h1_c1);

  wire [18:0] h2_s0, h2_c0, h2_s1, h2_c1;
  csa3to2 #(19) u_h2_0(h1_s0, h1_c0, h1_s1, h2_s0, h2_c0);
  csa3to2 #(19) u_h2_1(h1_c1, ht[6], ht[7], h2_s1, h2_c1);

  wire [18:0] h3_s0, h3_c0;
  csa3to2 #(19) u_h3_0(h2_s0, h2_c0, h2_s1, h3_s0, h3_c0);

  wire [18:0] hiS, hiC;
  csa3to2 #(19) u_h4_0(h3_s0, h3_c0, h2_c1, hiS, hiC);

  // Merge 4->3->2 + 32-bit CPA
  wire [31:0] hS32 = {13'd0, enHi16 ? hiS : 19'd0};
  wire [31:0] hC32 = {13'd0, enHi16 ? hiC : 19'd0};
  wire [31:0] f1_s, f1_c, finS, finC;
  csa3to2 #(32) u_f1(mainS32, mainC32, hS32, f1_s, f1_c);
  csa3to2 #(32) u_f2(f1_s, f1_c, hC32, finS, finC);
  wire [31:0] finalSum32 = finS + finC;

  // vdot2 high lane: 19-bit CPA + MSB sign restoration
  wire [18:0] hiSumU   = hiS + hiC;
  wire [31:0] d2High32 = {{14{~hiSumU[18]}}, hiSumU[17:0]};

  assign vdotRes64 = outIsVdot2 ? {d2High32, finalSum32} : {32'd0, finalSum32};
endmodule

// Textbook Golden Arithmetic Specification
module vdot_csa_spec (
  input  wire [2:0]   mode,
  input  wire [127:0] lowRawE8,
  input  wire [127:0] highRawE8,
  input  wire [255:0] e16Raw,
  input  wire [31:0]  outOldVd,
  output reg  [63:0]  vdotRes64
);
  wire [31:0] lo_sum =
    {{16{lowRawE8[15]}},  lowRawE8[15:0]}   + {{16{lowRawE8[31]}},  lowRawE8[31:16]}  +
    {{16{lowRawE8[47]}},  lowRawE8[47:32]}  + {{16{lowRawE8[63]}},  lowRawE8[63:48]}  +
    {{16{lowRawE8[79]}},  lowRawE8[79:64]}  + {{16{lowRawE8[95]}},  lowRawE8[95:80]}  +
    {{16{lowRawE8[111]}}, lowRawE8[111:96]} + {{16{lowRawE8[127]}}, lowRawE8[127:112]};

  wire [31:0] hi_sum =
    {{16{highRawE8[15]}},  highRawE8[15:0]}   + {{16{highRawE8[31]}},  highRawE8[31:16]}  +
    {{16{highRawE8[47]}},  highRawE8[47:32]}  + {{16{highRawE8[63]}},  highRawE8[63:48]}  +
    {{16{highRawE8[79]}},  highRawE8[79:64]}  + {{16{highRawE8[95]}},  highRawE8[95:80]}  +
    {{16{highRawE8[111]}}, highRawE8[111:96]} + {{16{highRawE8[127]}}, highRawE8[127:112]};

  wire [31:0] e16_sum =
    e16Raw[31:0]   + e16Raw[63:32]  + e16Raw[95:64]   + e16Raw[127:96] +
    e16Raw[159:128] + e16Raw[191:160] + e16Raw[223:192] + e16Raw[255:224];

  always @(*) begin
    case (mode)
      3'd0:    vdotRes64 = {32'd0, lo_sum};
      3'd1:    vdotRes64 = {32'd0, outOldVd + lo_sum};
      3'd2:    vdotRes64 = {hi_sum, lo_sum};
      3'd3:    vdotRes64 = {32'd0, lo_sum + hi_sum};
      3'd4:    vdotRes64 = {32'd0, outOldVd + lo_sum + hi_sum};
      3'd5:    vdotRes64 = {32'd0, e16_sum};
      3'd6:    vdotRes64 = {32'd0, outOldVd + e16_sum};
      default: vdotRes64 = 64'd0;
    endcase
  end
endmodule

// Parameterized per-mode wrappers for Yosys + ABC CEC equivalence checking
module vdot_rtl_m #(parameter [2:0] M = 3'd0) (
  input  wire [127:0] lowRawE8,
  input  wire [127:0] highRawE8,
  input  wire [255:0] e16Raw,
  input  wire [31:0]  outOldVd,
  output wire [63:0]  vdotRes64
);
  vdot_csa_rtl u_rtl (.mode(M), .lowRawE8(lowRawE8), .highRawE8(highRawE8), .e16Raw(e16Raw), .outOldVd(outOldVd), .vdotRes64(vdotRes64));
endmodule

module vdot_spec_m #(parameter [2:0] M = 3'd0) (
  input  wire [127:0] lowRawE8,
  input  wire [127:0] highRawE8,
  input  wire [255:0] e16Raw,
  input  wire [31:0]  outOldVd,
  output wire [63:0]  vdotRes64
);
  vdot_csa_spec u_spec (.mode(M), .lowRawE8(lowRawE8), .highRawE8(highRawE8), .e16Raw(e16Raw), .outOldVd(outOldVd), .vdotRes64(vdotRes64));
endmodule

// Miter with mode <= 6 assumption
module vdot_miter (
  input  wire [2:0]   mode,
  input  wire [127:0] lowRawE8,
  input  wire [127:0] highRawE8,
  input  wire [255:0] e16Raw,
  input  wire [31:0]  outOldVd,
  output wire         mismatch
);
  wire [63:0] res_rtl, res_spec;
  vdot_csa_rtl  u_rtl (.mode(mode), .lowRawE8(lowRawE8), .highRawE8(highRawE8), .e16Raw(e16Raw), .outOldVd(outOldVd), .vdotRes64(res_rtl));
  vdot_csa_spec u_spec(.mode(mode), .lowRawE8(lowRawE8), .highRawE8(highRawE8), .e16Raw(e16Raw), .outOldVd(outOldVd), .vdotRes64(res_spec));

  assign mismatch = (mode <= 3'd6) && (res_rtl !== res_spec);
endmodule
