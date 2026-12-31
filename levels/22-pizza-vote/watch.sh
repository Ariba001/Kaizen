cat votes.txt
sort votes.txt
sort votes.txt | uniq
sort votes.txt | uniq -c
sort votes.txt | uniq -c | sort -rn
sort votes.txt | uniq -c | sort -rn | head -n 1
grep pizza votes.txt | wc -l
ls | wc -l
