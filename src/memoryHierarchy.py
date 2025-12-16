import random
import pandas as pd


# Fully Associative Cache (L1, L2)
class FullyAssociativeCache:
    def __init__(self, size):
        self.size = size
        self.data = [None] * size
        self.tag = [None] * size
        self.valid = [0] * size
        self.lru = [0] * size

    def access(self, tag, value, time):
        """
        tag: 주소(또는 블록 번호)
        value: 저장하고자 하는 값 (여기선 Total Spend 등)
        time: 전역 타임스탬프 (LRU 갱신용)
        반환: True면 hit, False면 miss 후 적재
        """

        # 1. Hit 검사
        for i in range(self.size):
            if self.valid[i] == 1 and self.tag[i] == tag:
                self.lru[i] = time
                return True

        # 2. Miss → 교체 대상 선택 (LRU)
        victim = self.lru.index(min(self.lru))

        self.data[victim] = value
        self.tag[victim] = tag
        self.valid[victim] = 1
        self.lru[victim] = time

        return False


# 2-Way Set Associative Cache (L3: 256 elements = 128 sets * 2 ways)
class TwoWaySetAssociativeCache:
    def __init__(self, num_sets):
        self.num_sets = num_sets
        self.data = [[None, None] for _ in range(num_sets)]
        self.tag = [[None, None] for _ in range(num_sets)]
        self.valid = [[0, 0] for _ in range(num_sets)]
        self.lru = [[0, 0] for _ in range(num_sets)]

    def access(self, address, value, time):
        """
        address: 전체 주소 (CustomerID - 1)
        value: 저장할 값
        time: LRU 갱신용
        반환: True면 hit, False면 miss 후 적재
        """

        set_index = address % self.num_sets
        tag = address // self.num_sets

        # 1. 두 way 중 hit 검사
        for way in range(2):
            if self.valid[set_index][way] == 1 and self.tag[set_index][way] == tag:
                self.lru[set_index][way] = time
                return True

        # 2. Miss → LRU
        if self.lru[set_index][0] <= self.lru[set_index][1]:
            victim = 0
        else:
            victim = 1

        self.data[set_index][victim] = value
        self.tag[set_index][victim] = tag
        self.valid[set_index][victim] = 1
        self.lru[set_index][victim] = time

        return False


# L4 Memory (4096 slots)
class L4Memory:
    def __init__(self, size=4096):
        self.size = size
        self.data = [None] * size
        self.tag = [None] * size
        self.valid = [0] * size
        self.lru = [0] * size

    def access(self, address, value, time):
        """
        address: 전체 주소 (CustomerID - 1)
        value: 디스크(원본 데이터)에서 가져온 실제 값
        time: LRU 갱신용
        반환: True면 L4 hit, False면 L4 miss 후 적재
        """
        tag = address  # block size=1이므로 tag를 address 그대로 사용

        # 1. Hit 검사
        try:
            index_in_L4 = self.tag.index(tag)
            if self.valid[index_in_L4] == 1:
                self.lru[index_in_L4] = time
                return True
        except ValueError:
            # tag가 L4에 없는 경우
            pass

        # 2. Miss → LRU victim 선택
        victim = self.lru.index(min(self.lru))

        self.data[victim] = value
        self.tag[victim] = tag
        self.valid[victim] = 1
        self.lru[victim] = time

        return False


# 전체 메모리 계층 (L1 → L2 → L3 → L4)
class MemoryHierarchy:
    def __init__(self):
        # 크기 설정: L1(1), L2(16), L3(256), L4(4096)
        self.L1 = FullyAssociativeCache(size=1)
        self.L2 = FullyAssociativeCache(size=16)
        self.L3 = TwoWaySetAssociativeCache(num_sets=128)
        self.L4 = L4Memory(size=4096)

        self.time = 0
        self.total_access = 0
        self.hits_L1 = 0
        self.hits_L2 = 0
        self.hits_L3 = 0
        self.hits_L4 = 0

    def access(self, address, value):
        """
        address: 0 이상의 정수 (CustomerID - 1)
        value: 그 주소에 해당하는 실제 데이터 값 (Total Spend)
        """

        self.time += 1
        self.total_access += 1
        tag = address

        # 1) L1 접근
        if self.L1.access(tag, value, self.time):
            self.hits_L1 += 1
            return "L1 HIT"

        # 2) L2 접근 (L1 Miss)
        if self.L2.access(tag, value, self.time):
            self.hits_L2 += 1
            self.L1.access(tag, value, self.time)
            return "L2 HIT"

        # 3) L3 접근 (L2 Miss)
        if self.L3.access(address, value, self.time):
            self.hits_L3 += 1
            self.L2.access(tag, value, self.time)
            self.L1.access(tag, value, self.time)
            return "L3 HIT"

        # 4) L4 접근 (L3 Miss)
        if self.L4.access(address, value, self.time):
            self.hits_L4 += 1
            src = "L4 HIT"
        else:
            src = "L4 MISS (Disk Load)"

        # L4에서 가져온 데이터(혹은 Disk에서 가져온 데이터)를 L3 → L2 → L1으로
        self.L3.access(address, value, self.time)
        self.L2.access(tag, value, self.time)
        self.L1.access(tag, value, self.time)

        return src


# 실제 데이터 기반 시뮬레이션
if __name__ == "__main__":
    # 1. 데이터 로드 및 주소/값 매핑
    # CustomerID는 1부터 시작하므로, 배열 인덱스처럼 0부터 시작하게 -1
    try:
        df = pd.read_csv(
            "../Real-world data/Subscription_service_customer_behavior.csv"
        )
    except FileNotFoundError:
        print(
            "Error: Subscription_service_customer_behavior.csv 파일을 찾을 수 없습니다."
        )
        exit()

    data_map = {
        row["CustomerID"] - 1: row["Total Spend"] for index, row in df.iterrows()
    }
    max_address = len(data_map) - 1

    # 2. 시뮬레이션 시나리오: 지역성(Temporal Locality) 활용
    churn_addresses = df[df["Churn"] == 1]["CustomerID"].apply(lambda x: x - 1).tolist()

    num_accesses = 10000
    access_pattern = []

    for _ in range(num_accesses):
        if random.random() < 0.8:
            # 80% 확률로 Churn 고객 (자주 접근하는 데이터)
            if churn_addresses:
                addr = random.choice(churn_addresses)
            else:
                addr = random.randint(0, max_address)
        else:
            # 20% 확률로 전체 고객 중 랜덤 접근
            addr = random.randint(0, max_address)

        access_pattern.append(addr)

    # 3. 시뮬레이션 실행
    mem = MemoryHierarchy()
    print("--- Memory Hierarchy Simulation Start (Access Count: 10,000) ---")

    for addr in access_pattern:
        value = data_map.get(addr, 0)
        mem.access(addr, value=value)

    # 4. 결과 및 히트율 계산
    T = mem.total_access
    H1, H2, H3, H4 = mem.hits_L1, mem.hits_L2, mem.hits_L3, mem.hits_L4

    total_hits = H1 + H2 + H3 + H4
    overall_hit_ratio = total_hits / T if T > 0 else 0

    # 각 계층의 Local Hit Ratio 계산
    LHR1 = H1 / T if T > 0 else 0

    T2 = T - H1
    LHR2 = H2 / T2 if T2 > 0 else 0

    T3 = T2 - H2
    LHR3 = H3 / T3 if T3 > 0 else 0

    T4 = T3 - H3
    LHR4 = H4 / T4 if T4 > 0 else 0

    print("\n===== SIMULATION RESULTS (Total Access: {:,}) =====".format(T))
    print("Layer | Hits (H) | Total Access (T) | Local Hit Ratio (H/T)")
    print("------|----------|------------------|----------------------")
    print("  L1  | {:<8} | {:<16}| {:.4f}".format(H1, T, LHR1))
    print("  L2  | {:<8} | {:<16}| {:.4f}".format(H2, T2, LHR2))
    print("  L3  | {:<8} | {:<16}| {:.4f}".format(H3, T3, LHR3))
    print("  L4  | {:<8} | {:<16}| {:.4f}".format(H4, T4, LHR4))
    print("--------------------------------------------------")
    print("Overall Cache Hit Ratio (L1~L4): {:.4f}".format(overall_hit_ratio))
