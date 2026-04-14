#!/usr/bin/env ruby

def to_idx(sym_to_idx, sym, idx)
  if sym == "1"
    return idx
  else
    idx = sym_to_idx[sym]
    if !idx
      raise sym
    end
    return idx
  end
end

sym_to_idx = {}
idx = 0
File.open(ARGV[0]).each_line do |line|
  line.sub!(/#.*/, '')
  line.strip!
  next if line.empty?

  toks = line.split
  sym = toks[0]

  a = to_idx(sym_to_idx, toks[1], idx)
  b = to_idx(sym_to_idx, toks[2], idx)

  puts "#{a} #{b}"

  sym_to_idx[sym] = idx
  idx += 1
end
