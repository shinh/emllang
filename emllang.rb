#!/usr/bin/env ruby

prog = []
File.open(ARGV[0]).each_line do |line|
  line.sub!(/#.*/, '')
  line.strip!
  next if line.empty?

  toks = line.split
  if toks.size != 2
    raise "Invalid number of inputs"
  end
  prog << [toks[0].to_i, toks[1].to_i]
end

mem = [1.0] * prog.size

nip = 0
while true
  ip = nip
  nip = (nip + 1) % prog.size

  ai, bi = prog[ip]
  if ai < 0 || ai >= prog.size
    raise "OOB read: #{ai}"
  end
  if bi < 0 || bi >= prog.size
    raise "OOB read: #{bi}"
  end

  a = mem[ai]
  b = mem[bi]

  if ARGV[1] == "-d"
    STDERR.puts "ip=#{ip} eml(#{a}(#{ai}), #{b}(#{bi}))"
  end

  if a.nan?
    if b.nan?
      break
    else
      printf "%f\n", b
    end
    next
  end

  if b.nan?
    b = STDIN.gets.to_f
  end

  if b < 0
    if !b.finite?
      c = STDIN.getc
      b = c ? c.ord : 0
    elsif b >= -256
      putc b
    end
  end

  if b >= 0
    mem[ip] = Math.exp(a) - Math.log(b)
    if ARGV[1] == "-d"
      STDERR.puts "ip=#{ip} eml(#{a}, #{b}) => #{mem[ip]}"
    end
  end
end
