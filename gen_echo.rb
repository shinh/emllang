def eml(a, b)
  Math.exp(a) - Math.log(b)
end

nums = [[1.0, 0, "1", 1]]
seen = {1.0 => true}

5.times do |t|
  l = nums.size
  l.times do |i|
    l.times do |j|
      begin
        o = eml(nums[i][0], nums[j][0])
      rescue
        next
      end

      next if seen[o]
      seen[o] = true
      nums << [o, t, "eml(#{nums[i][2]},#{nums[j][2]})", [nums[i][3], nums[j][3]]]
    end
  end
end

puts nums.size

digits = []
nums.sort_by{|a|[a[0].nan? ? Float::INFINITY : a[0], *a[1..-1]]}.each do |vals|
  #digits << [k.to_i, v]
  a = vals * 1
  a[3] = a[3].inspect
  puts a * " "
end

m = {}
nums.each do |vals|
  v = vals[0]
  if m[v]
    if m[v][1] > vals[1]
      m[v] = vals
    end
  else
    m[v] = vals
  end
end

$lines = []
$expr_to_idx = {}

def emit_eml(a, b)
  raise a.to_s if !a.is_a?(Integer) && a != "$"
  raise b.to_s if !b.is_a?(Integer) && b != "$"

  idx = $lines.size
  $lines << "#{a} #{b}"
  return idx
end

def emit(r)
  if $expr_to_idx[r]
    $expr_to_idx[r]
  else
    if r == 1
      return nil
    else
      a = emit(r[0])
      b = emit(r[1])
      idx = $lines.size

      a = '$' if !a
      b = '$' if !b

      $expr_to_idx[r] = idx
      $lines << "#{a} #{b}"
      return idx
    end
  end
end

def output(idx)
  $lines << "0 #{idx}"
end

def input(neg_inf)
  arg = emit(neg_inf)
  emit_eml(arg, arg)
end

v5_5749 = m[5.57494152476088][3]
emit(v5_5749)
v7_1011 = m[7.101145805871234][3]
emit(v7_1011)

v256_633 = [v5_5749, [v7_1011, 1]]
emit(v256_633)

e256_633 = [v256_633, 1]
emit(e256_633)

inf = [e256_633, 1]

neg_inf = [1, inf]

neg_log_ch = input(neg_inf)  # ip=10

recip_ch = emit_eml(neg_log_ch, "$")

# EOF
maybe_nan = emit_eml(recip_ch, recip_ch)
emit_eml(maybe_nan, maybe_nan)

log_ch = emit_eml(emit(neg_inf), recip_ch)

ch_256 = emit_eml(log_ch, emit(e256_633))

emit_eml(0, ch_256)

#emit([neg_inf, e256_633])

# emit([inf, inf])

zero = [neg_inf, 1]
emit(zero)

one = [zero, 1]
emit(one)

File.open("echo.eml", "w") do |of|
  $lines.each do |line|
    of.puts line.gsub('$'){$lines.size - 1}
  end
end

puts "size: #{$lines.size}"
